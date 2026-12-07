from functools import wraps
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import DatabaseError, IntegrityError, connection, transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_POST
from .forms import SignupForm, EmailAuthenticationForm, AvailabilityForm, ActivityForm
from .models import Availability, Activity, Assignment
from . import services
from security.throttle import keys_for, is_locked, record_failure, clear_failures


@require_http_methods(['GET', 'HEAD'])
def health(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT 1')
            cursor.fetchone()
        # Também detecta banco sem as migrações principais, sem expor registros.
        from .models import User
        User.objects.exists()
    except DatabaseError:
        response = JsonResponse({'status': 'down', 'database': 'unavailable', 'service': 'semprejusto-conecta'}, status=503)
    else:
        response = JsonResponse({'status': 'up', 'database': 'ok', 'service': 'semprejusto-conecta'})
    response['Cache-Control'] = 'no-store'
    return response


def coordinator_required(view):
    @login_required
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        if request.user.role != 'coordenador':
            raise PermissionDenied
        return view(request, *args, **kwargs)
    return wrapped


def volunteer_required(view):
    @login_required
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        if request.user.role != 'voluntario':
            raise PermissionDenied
        return view(request, *args, **kwargs)
    return wrapped


def show_error(request, error):
    for message in error.messages:
        messages.error(request, message)


@require_http_methods(['GET', 'POST'])
def signin(request):
    if request.user.is_authenticated:
        return redirect('home')
    form = EmailAuthenticationForm(request, data=request.POST or None)
    if request.method == 'POST':
        keys = keys_for(request, request.POST.get('username', ''))
        if is_locked(keys):
            form.add_error(None, 'Não foi possível entrar. Confira suas credenciais ou tente novamente mais tarde.')
        elif form.is_valid():
            clear_failures(keys)
            login(request, form.get_user())
            return redirect('home')
        else:
            record_failure(keys)
    return render(request, 'registration/login.html', {'form': form})


@require_http_methods(['GET', 'POST'])
def signup(request):
    if request.user.is_authenticated:
        return redirect('home')
    form = SignupForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        try:
            with transaction.atomic():
                form.save()
        except IntegrityError:
            form.add_error('email', 'Não foi possível cadastrar este e-mail.')
        else:
            messages.success(request, 'Cadastro concluído. Entre com seu e-mail e sua senha.')
            return redirect('login')
    return render(request, 'registration/signup.html', {'form': form})


@require_POST
@login_required
def signout(request):
    logout(request)
    return redirect('login')


@login_required
def home(request):
    return redirect('coordination' if request.user.role == 'coordenador' else 'availability')


@volunteer_required
@require_http_methods(['GET', 'POST'])
def availability(request, pk=None):
    instance = get_object_or_404(Availability, pk=pk, volunteer=request.user) if pk else Availability(volunteer=request.user)
    form = AvailabilityForm(request.POST or None, instance=instance)
    if request.method == 'POST' and form.is_valid():
        try:
            services.save_availability(form.save(commit=False))
        except ValidationError as exc:
            form.add_error(None, exc)
        else:
            messages.success(request, 'Disponibilidade atualizada.' if pk else 'Disponibilidade registrada com sucesso.')
            return redirect('availability')
    records = Availability.objects.filter(volunteer=request.user, date__gte=timezone.localdate()).order_by('date', 'start_time')
    return render(request, 'core/availability.html', {'form': form, 'records': records, 'editing': bool(pk)})


@volunteer_required
@require_POST
def availability_delete(request, pk):
    record = get_object_or_404(Availability, pk=pk, volunteer=request.user)
    try:
        services.delete_availability(record)
    except ValidationError as exc:
        show_error(request, exc)
    else:
        messages.success(request, 'Disponibilidade excluída.')
    return redirect('availability')


@volunteer_required
def my_schedule(request):
    assignments = Assignment.objects.filter(volunteer=request.user, activity__status='publicada').select_related('activity').prefetch_related('activity__assignments__volunteer').order_by('activity__date', 'activity__start_time')
    return render(request, 'core/my_schedule.html', {'assignments': assignments})


@coordinator_required
def coordination(request):
    activities = Activity.objects.all().prefetch_related('assignments').order_by('date', 'start_time')
    return render(request, 'core/coordination.html', {
        'activities': activities, 'planned_count': activities.filter(status='planejada').count(),
        'published_count': activities.filter(status='publicada').count(),
    })


@coordinator_required
@require_http_methods(['GET', 'POST'])
def activity_create(request):
    form = ActivityForm(request.POST or None, instance=Activity(coordinator=request.user))
    if request.method == 'POST' and form.is_valid():
        activity = form.save()
        messages.success(request, 'Atividade cadastrada. Agora organize a equipe.')
        return redirect('activity_detail', pk=activity.pk)
    return render(request, 'core/activity_form.html', {'form': form})


@coordinator_required
@require_http_methods(['GET', 'POST'])
def activity_detail(request, pk):
    activity = get_object_or_404(Activity, pk=pk)
    selected_ids = list(activity.assignments.values_list('volunteer_id', flat=True))
    suggested = False
    if request.method == 'POST':
        action = request.POST.get('action')
        try:
            if action == 'suggest':
                if activity.status != 'planejada':
                    raise ValidationError('Reabra a escala antes de alterar a equipe.')
                selected_ids = [u.pk for u in services.suggest_team(activity)]
                suggested = True
                messages.info(request, 'Sugestão pronta para revisão. Salve a equipe antes de publicar.')
            elif action == 'save':
                services.set_team(activity, request.POST.getlist('volunteers'),
                                  {key.removeprefix('responsibility_'): value for key, value in request.POST.items() if key.startswith('responsibility_')})
                messages.success(request, 'Equipe salva. Confira as responsabilidades antes de publicar.')
                return redirect('activity_detail', pk=pk)
            elif action == 'publish':
                services.publish_activity(activity)
                messages.success(request, 'Escala publicada. Os voluntários já podem consultar suas participações.')
                return redirect('activity_detail', pk=pk)
            elif action == 'reopen':
                services.reopen_activity(activity)
                messages.info(request, 'Escala reaberta para revisão. Publique novamente após os ajustes.')
                return redirect('activity_detail', pk=pk)
            else:
                raise ValidationError('Ação inválida.')
        except ValidationError as exc:
            show_error(request, exc)
    activity.refresh_from_db()
    eligible = list(services.eligible_volunteers(activity))
    current_assignments = list(activity.assignments.select_related('volunteer'))
    return render(request, 'core/activity_detail.html', {
        'activity': activity, 'eligible': eligible, 'selected_ids': selected_ids,
        'team': current_assignments, 'team_count': len(current_assignments),
        'suggested': suggested,
    })
