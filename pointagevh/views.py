from django.contrib.auth.decorators import login_required
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login, logout
from django.shortcuts import redirect, render, get_object_or_404
from django.http import (
    HttpRequest,
    HttpResponse,
    HttpResponseForbidden
)
from django.contrib.auth.models import User
from django.contrib.auth.hashers import make_password

from django.db.models import Q
from django.db import transaction
from django.urls import reverse

from .forms import LoginForm

from .models import (
    AttendanceSession,
    Department,
    Member,
    MemberDepartment,
    Presence,
    UserDepartment,
    UserProfile,
    Activity,
    Tribe,
    MemberTribe,
    UserTribe,
)



# ==============================
# GESTION DES ROLES
# ==============================


def get_user_role(user):

    if not user.is_authenticated:
        return None

    try:
        return user.profile.role

    except UserProfile.DoesNotExist:
        return None



def is_admin(user):
    # Un superutilisateur ou un membre du personnel est toujours considéré comme admin
    if user.is_superuser or user.is_staff:
        return True
    return get_user_role(user) == UserProfile.ROLE_ADMIN



def is_responsable(user):
    # Un superutilisateur ou un membre du personnel peut aussi agir comme responsable
    if user.is_superuser or user.is_staff:
        return True
    return get_user_role(user) == UserProfile.ROLE_RESPONSABLE


def is_responsable_tribu(user):
    if user.is_superuser or user.is_staff:
        return True
    return get_user_role(user) == UserProfile.ROLE_RESPONSABLE_TRIBE



def is_ecodim(user):
    # Un superutilisateur ou un membre du personnel peut aussi agir comme ecodim
    if user.is_superuser or user.is_staff:
        return True
    return get_user_role(user) == UserProfile.ROLE_ECODIM




def _departments_for_user(user):

    return Department.objects.filter(
        userdepartment__user=user
    )


def _tribes_for_user(user):

    return Tribe.objects.filter(
        usertribe__user=user
    )





# ==============================
# AUTHENTIFICATION
# ==============================


def login_view(request: HttpRequest):

    if request.method == "POST":

        form = LoginForm(request.POST)


        if form.is_valid():

            username = form.cleaned_data["username"]
            password = form.cleaned_data["password"]


            user = authenticate(
                request,
                username=username,
                password=password
            )


            if user:

                login(
                    request,
                    user
                )

                return redirect(
                    "dashboard"
                )


            return render(
                request,
                "registration/login.html",
                {
                    "form":form,
                    "error":"Identifiants invalides"
                }
            )


    else:

        form = LoginForm()



    return render(
        request,
        "registration/login.html",
        {
            "form":form
        }
    )





def logout_view(request):

    logout(request)

    return redirect(
        "login"
    )





# ==============================
# DASHBOARD
# ==============================


@login_required
def dashboard(request: HttpRequest):


    sessions = (
        AttendanceSession.objects
        .select_related("activity")
        .order_by("-created_at")[:10]
    )


    latest_session = (
        sessions[0]
        if sessions
        else None
    )


    total_participants = 0
    males = 0
    females = 0


    latest_presences = []



    if latest_session:


        presences = (
            Presence.objects
            .filter(
                Q(service_1=True) | Q(service_2=True),
                attendance_session=latest_session
            )
            .select_related("member")
        )


        member_ids = (
            presences
            .values_list(
                "member_id",
                flat=True
            )
            .distinct()
        )


        total_participants = member_ids.count()


        males = Member.objects.filter(
            id__in=member_ids,
            sex=Member.SEX_MALE
        ).count()



        females = Member.objects.filter(
            id__in=member_ids,
            sex=Member.SEX_FEMALE
        ).count()

        # Calcul des pourcentages pour le "Gros Noyau"
        male_percentage = (males / total_participants * 100) if total_participants > 0 else 0
        female_percentage = (females / total_participants * 100) if total_participants > 0 else 0
        participation_rate = (total_participants / Member.objects.count() * 100) if Member.objects.exists() else 0


        latest_presences = (
            presences
            .order_by("-created_at")[:15]
        )




    stats_by_session = []


    for session in sessions:
        count = (
            Presence.objects
            .filter(
                Q(service_1=True) | Q(service_2=True),
                attendance_session=session
            )
            .values(
                "member_id"
            )
            .distinct()
            .count()
        )


        stats_by_session.append(
            {
                "session":session,
                "count":count
            }
        )





    department_stats=[]


    for department in Department.objects.all():


        count = (
            MemberDepartment.objects
            .filter(
                department=department
            )
            .count()
        )


        department_stats.append(
            {
                "department":department,
                "count":count
            }
        )




    return render(
        request,
        "dashboard/index.html",
        {


            "total_participants":
                total_participants,


            "total_members": Member.objects.count(),


            "total_departments":
                Department.objects.count(),

            "total_tribes":
                Tribe.objects.count(),




            "males":
                males,
            "male_percentage": round(male_percentage, 1),
            "females":
                females,
            "female_percentage": round(female_percentage, 1),
            "participation_rate": round(participation_rate, 1),


            "females":
                females,



            "latest_session":
                latest_session,



            "latest_presences":
                latest_presences,


            "stats_by_session":
                stats_by_session,


            "department_stats":
                department_stats,

            "tribe_stats": [
                {"tribe": t, "count": MemberTribe.objects.filter(tribe=t).count()}
                for t in Tribe.objects.all()
            ],

            "role":

                get_user_role(request.user),



            "is_admin":
                is_admin(request.user),


            "is_responsable":
                is_responsable(request.user),


            "is_ecodim":
                is_ecodim(request.user),

        }
    )






# ==============================
# POINTAGE
# ==============================


@login_required
def responsable_pointage(request, session_id):


    if not (
        is_admin(request.user)
        or is_responsable(request.user)
        or is_responsable_tribu(request.user)
        or is_ecodim(request.user)
        or is_responsable_tribu(request.user)

    ):

        return HttpResponseForbidden(
            "Accès refusé"
        )



    session = get_object_or_404(
        AttendanceSession,
        id=session_id
    )



    current_dept = None
    if is_admin(request.user):

        members = (
            Member.objects
            .all()
            .order_by("full_name")
        )


    else:


        departments = _departments_for_user(
            request.user
        )


        current_dept = departments.first() if departments.exists() else None
        members = (
            Member.objects
            .filter(
                memberdepartment__department__in=departments
            )
            .distinct()
            .order_by("full_name")
        )





    if request.method=="POST":
        s1_ids = [int(k.replace("s1_", "")) for k in request.POST if k.startswith("s1_")]
        s2_ids = [int(k.replace("s2_", "")) for k in request.POST if k.startswith("s2_")]

        with transaction.atomic():


            for member in members:


                Presence.objects.update_or_create(

                    attendance_session=session,

                    member=member,
                    defaults={
                        "service_1": member.id in s1_ids,
                        "service_2": member.id in s2_ids,
                    }

                )


        return redirect(
            reverse(
                "responsable_pointage",
                args=[session.id]
            )
        )




    presences = Presence.objects.filter(
        attendance_session=session,
        member__in=members
    )

    presence_map = {
        p.member_id: p
        for p in presences
    }



    return render(
        request,
        "responsable/pointage.html",
        {
            "session":session,
            "members":members,
            "presence_map":presence_map,
            "current_dept": current_dept,
            "responsible_name": request.user.get_full_name() or request.user.username
        }
    )







# ==============================
# AJOUT MEMBRE
# ==============================


@login_required
def tribe_management(request):
    # gestion des tribus (même interface que départements)
    if not is_admin(request.user):
        return HttpResponseForbidden("Accès refusé")

    tribes = Tribe.objects.all()

    if request.method == "POST":
        name = request.POST.get("name")
        if name:
            Tribe.objects.create(name=name)
        return redirect("tribe_management")

    return render(
        request,
        "admin/tribes.html",
        {"tribes": tribes},
    )


@login_required
def tribe_edit(request, tribe_id):
    if not is_admin(request.user):
        return HttpResponseForbidden("Accès refusé")

    tribe = get_object_or_404(Tribe, id=tribe_id)

    if request.method == "POST":
        name = request.POST.get("name")
        if name:
            tribe.name = name
            tribe.save()
            return redirect("tribe_management")


    return render(request, "admin/tribe_edit.html", {"tribe": tribe})


@login_required
def tribe_delete(request, tribe_id):
    if not is_admin(request.user):
        return HttpResponseForbidden("Accès refusé")

    tribe = get_object_or_404(Tribe, id=tribe_id)

    if request.method == "POST":
        tribe.delete()
        return redirect("tribe_management")

    return render(
        request,
        "admin/tribe_confirm_delete.html",
        {"tribe": tribe},
    )


@login_required
def member_add(request):


    # Autorise aussi l'admin Django (superuser/staff) même si UserProfile
    # n'existe pas encore pour cet utilisateur.
    if not (
        request.user.is_superuser
        or request.user.is_staff
        or is_admin(request.user)
        or is_responsable(request.user)
        or is_responsable_tribu(request.user)
        or is_ecodim(request.user)
    ):

        return HttpResponseForbidden(
            "Accès refusé"
        )



    # Pour l'ajout manuel, on veut que l'admin choisisse le(s) département(s)
    # et/ou la(les) tribu(s) d'appartenance du membre.
    if is_admin(request.user):
        departments_all = Department.objects.all().order_by("name")
        default_department_ids = list(
            _departments_for_user(request.user).values_list("id", flat=True)
        )

        tribes_all = Tribe.objects.all().order_by("name")
        default_tribe_ids = list(
            _tribes_for_user(request.user).values_list("id", flat=True)
        )
    else:
        # Responsable / Écodim: par défaut, on restreint l'affiliation à leurs départements / tribus
        departments_all = _departments_for_user(request.user).order_by("name")
        default_department_ids = list(
            departments_all.values_list("id", flat=True)
        )

        tribes_all = _tribes_for_user(request.user).order_by("name")
        default_tribe_ids = list(
            tribes_all.values_list("id", flat=True)
        )


    if request.method=="POST":

        full_name = request.POST.get("full_name")
        sex = request.POST.get("sex")

        department_ids = request.POST.getlist("departments")
        tribe_ids = request.POST.getlist("tribes")

        photo = request.FILES.get("photo")

        member = Member.objects.create(
            full_name=full_name,
            sex=sex,
            photo=photo
        )

        if department_ids:
            departments_selected = Department.objects.filter(id__in=department_ids)
        else:
            # sécurité: si aucun département n'est coché
            departments_selected = Department.objects.filter(id__in=default_department_ids)

        for dep in departments_selected:
            MemberDepartment.objects.create(
                member=member,
                department=dep
            )

        if tribe_ids:
            tribes_selected = Tribe.objects.filter(id__in=tribe_ids)
        else:
            # sécurité: si aucune tribu n'est coché
            tribes_selected = Tribe.objects.filter(id__in=default_tribe_ids)

        for t in tribes_selected:
            MemberTribe.objects.create(
                member=member,
                tribe=t
            )

        return redirect("dashboard")


    return render(
        request,
        "responsable/member_add.html",
        {
            "departments_all": departments_all,
            "default_department_ids": default_department_ids,
            "tribes_all": tribes_all,
            "default_tribe_ids": default_tribe_ids,
        }
    )








# ==============================
# SUPPRESSION
# ==============================


@login_required
def member_delete(request, member_id):


    if not is_admin(request.user):

        return HttpResponseForbidden(
            "Seul l'administrateur peut supprimer"
        )



    member=get_object_or_404(
        Member,
        id=member_id
    )



    if request.method=="POST":

        member.delete()

        return redirect(
            "dashboard"
        )



    return render(
        request,
        "admin/member_confirm_delete.html",
        {
            "member":member
        }
    )

@login_required
def user_management(request):

    if not is_admin(request.user):
        return HttpResponseForbidden(
            "Accès réservé aux administrateurs"
        )

    users = User.objects.select_related(
        "profile"
    ).all()

    departments = Department.objects.all()
    tribes = Tribe.objects.all().order_by("name")

    if request.method == "POST":

        username = request.POST.get("username")
        password = request.POST.get("password")
        role = request.POST.get("role")

        # Informations du membre
        full_name = request.POST.get("full_name")
        sex = request.POST.get("sex")
        photo = request.FILES.get("photo")

        department_ids = request.POST.getlist("departments")
        tribe_ids = request.POST.getlist("tribes")

        if not (username and password and full_name and sex):
            return redirect("user_management")

        # Vérifier qu'il existe au moins une affiliation
        if not department_ids and not tribe_ids:
            return redirect("user_management")

        with transaction.atomic():

            # Création du membre
            member = Member.objects.create(
                full_name=full_name,
                sex=sex,
                photo=photo,
            )

            # Départements du membre
            for dep_id in department_ids:
                MemberDepartment.objects.create(
                    member=member,
                    department_id=dep_id
                )

            # Tribus du membre
            for tribe_id in tribe_ids:
                MemberTribe.objects.create(
                    member=member,
                    tribe_id=tribe_id
                )

            # Création du compte utilisateur
            user = User.objects.create_user(
                username=username,
                password=password
            )

            # Profil
            UserProfile.objects.create(
                user=user,
                role=role
            )

            # Liaison membre <-> utilisateur
            member.user = user
            member.save()

            # Affectation du responsable de département
            if role == UserProfile.ROLE_RESPONSABLE and department_ids:
                UserDepartment.objects.create(
                    user=user,
                    department_id=department_ids[0]
                )

            # Affectation du responsable de tribu
            elif role == UserProfile.ROLE_RESPONSABLE_TRIBE:
                for tribe_id in tribe_ids:
                    UserTribe.objects.create(
                        user=user,
                        tribe_id=tribe_id
                    )

        return redirect("user_management")

    return render(
        request,
        "admin/users.html",
        {
            "users": users,
            "departments": departments,
            "tribes": tribes,
            "roles": UserProfile.ROLE_CHOICES,
        }
    )
@login_required
def user_edit(request, user_id):
    if not is_admin(request.user):
        return HttpResponseForbidden("Accès réservé aux administrateurs")
    
    user_to_edit = get_object_or_404(User, id=user_id)
    # S'assurer que le profil existe
    profile, created = UserProfile.objects.get_or_create(user=user_to_edit)
    
    departments = Department.objects.all()
    user_dept = UserDepartment.objects.filter(user=user_to_edit).first()
    # Tribu(s) sélectionnées (pour affichage multi-select)
    current_tribe_ids = list(UserTribe.objects.filter(user=user_to_edit).values_list("tribe_id", flat=True))
    
    if request.method == "POST":

        username = request.POST.get("username")
        password = request.POST.get("password")
        role = request.POST.get("role")
        department_id = request.POST.get("department")
        photo = request.FILES.get("photo")

        # Liste des tribus sélectionnées (utile pour RESPONSABLE_TRIBE)
        tribe_ids = request.POST.getlist("tribes")

        with transaction.atomic():
            user_to_edit.username = username
            if password:
                user_to_edit.set_password(password)
            user_to_edit.save()

            profile.role = role
            profile.save()

            if hasattr(user_to_edit, "member"):

                if photo:
                    user_to_edit.member.photo = photo
                    user_to_edit.member.save()

            # Mise à jour du département
            UserDepartment.objects.filter(user=user_to_edit).delete()
            if department_id:
                UserDepartment.objects.create(user=user_to_edit, department_id=department_id)

            # Mise à jour des tribus (pour RESPONSABLE_TRIBE)
            UserTribe.objects.filter(user=user_to_edit).delete()
            if role == UserProfile.ROLE_RESPONSABLE_TRIBE and tribe_ids:
                for tribe_id in tribe_ids:
                    UserTribe.objects.create(user=user_to_edit, tribe_id=tribe_id)

        return redirect("user_management")

    return render(request, "admin/user_edit.html", {
        "user_to_edit": user_to_edit,
        "profile": profile,
        "departments": departments,
        "tribes": Tribe.objects.all().order_by("name"),
        "roles": UserProfile.ROLE_CHOICES,
        "current_dept_id": user_dept.department_id if user_dept else None,
        "current_tribe_ids": current_tribe_ids,
    })

@login_required
@login_required
def user_delete(request, user_id):

    if not is_admin(request.user):
        return HttpResponseForbidden("Accès réservé aux administrateurs")

    user_to_delete = get_object_or_404(User, id=user_id)

    if user_to_delete == request.user:
        return HttpResponseForbidden(
            "Vous ne pouvez pas supprimer votre propre compte."
        )

    if request.method == "POST":

        # Supprimer le membre lié
        if hasattr(user_to_delete, "member"):
            user_to_delete.member.delete()

        # Supprimer le compte
        user_to_delete.delete()

        return redirect("user_management")

    return render(
        request,
        "admin/user_confirm_delete.html",
        {
            "user_to_delete": user_to_delete
        }
    )

@login_required
def member_edit(request, member_id):

    if not is_admin(request.user):
        return HttpResponseForbidden("Accès réservé aux administrateurs")


    member = get_object_or_404(Member, id=member_id)


    if request.method == "POST":

        full_name = request.POST.get("full_name")
        sex = request.POST.get("sex")

        department_ids = request.POST.getlist("departments")
        tribe_ids = request.POST.getlist("tribes")

        photo = request.FILES.get("photo")


        with transaction.atomic():

            member.full_name = full_name
            member.sex = sex


            # Mise à jour photo
            if photo:
                member.photo = photo


            member.save()



            # Mise à jour départements
            MemberDepartment.objects.filter(
                member=member
            ).delete()


            for dep_id in department_ids:
                MemberDepartment.objects.create(
                    member=member,
                    department_id=dep_id
                )



            # Mise à jour tribus
            MemberTribe.objects.filter(
                member=member
            ).delete()


            for tribe_id in tribe_ids:
                MemberTribe.objects.create(
                    member=member,
                    tribe_id=tribe_id
                )


        return redirect("member_list")



    departments_all = Department.objects.all().order_by("name")


    tribes_all = Tribe.objects.all().order_by("name")



    current_dept_ids = list(
        MemberDepartment.objects.filter(
            member=member
        ).values_list(
            "department_id",
            flat=True
        )
    )



    current_tribe_ids = list(
        MemberTribe.objects.filter(
            member=member
        ).values_list(
            "tribe_id",
            flat=True
        )
    )



    return render(
        request,
        "admin/member_edit.html",
        {
            "member": member,

            "departments_all": departments_all,

            "current_dept_ids": current_dept_ids,


            "tribes_all": tribes_all,

            "current_tribe_ids": current_tribe_ids,
        }
    )

@login_required
def department_management(request):
    if not is_admin(request.user):
        return HttpResponseForbidden(
            "Accès refusé"
        )

    departments = Department.objects.all()



    if request.method=="POST":


        name=request.POST.get(
            "name"
        )


        Department.objects.create(
            name=name
        )


        return redirect(
            "department_management"
        )



    return render(
        request,
        "admin/departments.html",
        {
            "departments":departments
        }
    )

@login_required
def department_edit(request, department_id):
    if not is_admin(request.user):
        return HttpResponseForbidden("Accès refusé")
    
    department = get_object_or_404(Department, id=department_id)
    
    if request.method == "POST":
        name = request.POST.get("name")
        if name:
            department.name = name
            department.save()
            return redirect("department_management")
            
    return render(request, "admin/department_edit.html", {"department": department})

@login_required
def department_delete(request, department_id):
    if not is_admin(request.user):
        return HttpResponseForbidden("Accès refusé")
    
    department = get_object_or_404(Department, id=department_id)
    
    if request.method == "POST":
        department.delete()
        return redirect("department_management")
        
    return render(
        request, 
        "admin/department_confirm_delete.html", 
        {
            "department": department
        }
    )

@login_required
def activity_create(request):


    if not is_admin(request.user):

        return HttpResponseForbidden(
            "Accès refusé"
        )



    if request.method=="POST":


        name=request.POST.get(
            "name"
        )


        date=request.POST.get(
            "starts_at"
        )



        activity=Activity.objects.create(

            name=name,

            starts_at=date

        )


        AttendanceSession.objects.create(

            activity=activity,

            label=f"Pointage {name}"

        )


        return redirect(
            "dashboard"
        )



    activities = (
        Activity.objects
        .order_by("-starts_at")
        .all()[:10]
    )

    return render(
        request,
        "admin/activity_create.html",
        {
            "activities": activities,
        }
    )


@login_required
def activity_delete_inline(request, activity_id: int):
    if not is_admin(request.user):
        return HttpResponseForbidden("Accès refusé")

    if request.method != "POST":
        return HttpResponseForbidden("Méthode non autorisée")

    activity = get_object_or_404(Activity, id=activity_id)

    # Supprimer l'activity => CASCADE sur AttendanceSession + Presence
    activity.delete()

    return redirect("activity_create")


@login_required
def activity_update_inline(request, activity_id: int):
    if not is_admin(request.user):
        return HttpResponseForbidden("Accès refusé")

    activity = get_object_or_404(Activity, id=activity_id)

    if request.method == "POST":
        name = request.POST.get("name")
        starts_at = request.POST.get("starts_at")

        if name:
            activity.name = name
        if starts_at:
            activity.starts_at = starts_at
        activity.save()

        AttendanceSession.objects.filter(activity=activity).update(
            label=f"Pointage {activity.name}"
        )

        return redirect("activity_create")

    return render(
        request,
        "admin/activity_update_inline.html",
        {
            "activity": activity,
        },
    )


# ==============================
# PRÉSENCE (Membres ajoutés / responsables / ecodim)
# ==============================


@login_required
def choose_presence_session(request: HttpRequest):
    if not (is_responsable(request.user) or is_ecodim(request.user) or is_admin(request.user) or is_responsable_tribu(request.user)):
        return HttpResponseForbidden("Accès refusé")

    sessions = (
        AttendanceSession.objects
        .select_related("activity")
        .filter(is_open=True)
        .order_by("-created_at")
    )

    # Petite limitation pour éviter une liste trop longue
    sessions = sessions[:20]

    return render(
        request,
        "dashboard/choose_session.html",
        {
            "sessions": sessions,
        },
    )


@login_required
def presence_mark(request: HttpRequest, session_id: int):
    if not (is_admin(request.user) or is_responsable(request.user) or is_responsable_tribu(request.user) or is_ecodim(request.user)):
        return HttpResponseForbidden("Accès refusé")

    # Important: on n'autorise que la présence des comptes *non-admin*.
    # Les cases du formulaire ne sont que des marqueurs (service_1/service_2)
    # et l'enregistrement ne concerne que les objets Member.




    session = get_object_or_404(AttendanceSession, id=session_id)

    # Membres visibles:
    # - admin => tous
    # - responsable département / ecodim => via départements
    # - responsable tribu => via tribus (et/ou départements si remplis)
    if is_admin(request.user):
        members = Member.objects.all().order_by("full_name")
        current_department = None
    else:
        departments = _departments_for_user(request.user)
        user_tribes = _tribes_for_user(request.user)

        dept_members = Member.objects.filter(
            memberdepartment__department__in=departments
        )

        tribe_members = Member.objects.filter(
            membertribe__tribe__in=user_tribes
        )

        if is_responsable_tribu(request.user):
            # Affichage : la tribu comme périmètre (comme le département pour les autres rôles)
            if user_tribes.exists():
                members = tribe_members.distinct().order_by("full_name")
            else:
                members = dept_members.distinct().order_by("full_name")

            # Pour l'entête UI
            current_department = None

        elif is_ecodim(request.user) and not departments.exists():
            members = tribe_members.distinct().order_by("full_name")
            current_department = None

        else:
            members = dept_members.distinct().order_by("full_name")
            current_department = departments.first() if departments.count() == 1 else None




    if request.method == "POST":
        s1_ids = [int(k.replace("s1_", "")) for k in request.POST if k.startswith("s1_")]
        s2_ids = [int(k.replace("s2_", "")) for k in request.POST if k.startswith("s2_")]



        with transaction.atomic():
            for member in members:
                # On ne met à jour que si la case est cochée dans le formulaire.
                # Si elle n'est pas là, c'est soit qu'elle n'est pas cochée,
                # soit qu'elle était 'disabled' (déjà pointée par un autre dept).
                defaults = {}
                if member.id in s1_ids: defaults["service_1"] = True
                if member.id in s2_ids: defaults["service_2"] = True
                
                if defaults:
                    Presence.objects.update_or_create(
                        attendance_session=session, member=member, defaults=defaults)

        return redirect(reverse("presence_mark", args=[session.id]))

    # Récupération de toutes les présences de la session (pour l'anti-doublon inter-département)
    global_presence_map = {
        p.member_id: p for p in Presence.objects.filter(attendance_session=session)
    }

    # Construction de la liste attendue par le template
    members_data = []
    total_members = 0
    total_pointed = 0

    for member in members:
        total_members += 1
        p_obj = global_presence_map.get(member.id)
        if p_obj and (p_obj.service_1 or p_obj.service_2):
            total_pointed += 1

        members_data.append({
            'member': member,
            'global_presence': p_obj,
        })

    percent_pointed = (total_pointed / total_members * 100) if total_members > 0 else 0
    total_non_pointed = total_members - total_pointed


    return render(
        request,
        "dashboard/presence_mark.html",
        {

            "session": session,
            "members_data": members_data,
            "current_department": current_department,
            "total_members": total_members,
            "total_pointed": total_pointed,
            "total_non_pointed": total_non_pointed,
            "percent_pointed": percent_pointed,
        },
    )

@login_required
def member_list(request):
    # Autorise les administrateurs et les responsables/écodim
    if not (is_admin(request.user) or is_responsable(request.user) or is_ecodim(request.user) or is_responsable_tribu(request.user)):
        return HttpResponseForbidden("Accès réservé aux profils autorisés")

    dept_id = request.GET.get('department')
    search_query = request.GET.get('search', '')

    # Base: membres visibles selon le rôle
    if is_admin(request.user):
        members = Member.objects.all()
        departments_for_filter = Department.objects.all().order_by("name")
    else:
        user_departments = _departments_for_user(request.user)
        user_tribes = _tribes_for_user(request.user)

        # Filtrage de base via départements (fiable)
        dept_qs = Member.objects.filter(
            memberdepartment__department__in=user_departments
        )

        # Filtrage via tribus (peut être vide si les associations MemberTribe ne sont pas remplies)
        tribe_qs = Member.objects.filter(
            membertribe__tribe__in=user_tribes
        )

        # Pour ECODIM : on veut qu'il voie au moins ses membres via départements.
        # Pour les responsables tribu : on ajoute éventuellement les membres via tribus.
        if is_ecodim(request.user) and not user_departments.exists():
            members = tribe_qs
        else:
            # union() ne supporte pas distinct/prefetch sur certaines configs,
            # mais ici c'est OK car le template gère bien les listes.
            members = dept_qs.union(tribe_qs)

        departments_for_filter = user_departments.order_by("name")


    # optimisation/affichage
    # Note: prefetch_related après union() n'est pas supporté sur certaines versions Django.
    members = members.order_by("full_name")




    # Ne filtrer par département que si l'utilisateur gère des départements
    # (sinon, ex: ECODIM qui ne dépend que de MemberTribe).
    if dept_id and (is_admin(request.user) or is_responsable(request.user)):
        members = members.filter(memberdepartment__department_id=dept_id)


    if search_query:
        members = members.filter(
            Q(full_name__icontains=search_query) |
            Q(external_id__icontains=search_query)
        )

    departments = departments_for_filter

    return render(
        request,
        "admin/members.html",
        {
            "members": members,
            "departments": departments,
            "selected_dept": int(dept_id) if dept_id and dept_id.isdigit() else None,
            "search_query": search_query,
        },
    )
