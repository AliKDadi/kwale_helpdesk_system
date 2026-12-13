from django import forms
from django.contrib.auth import password_validation
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.models import User

from .models import Category, Comment, Department, Profile, Ticket, DEFAULT_PASSWORD


class TicketForm(forms.ModelForm):
    class Meta:
        model = Ticket
        fields = ["category", "priority", "subject", "description", "attachment"]
        widgets = {
            "subject": forms.TextInput(attrs={"placeholder": "Short summary of the problem"}),
            "description": forms.Textarea(attrs={
                "rows": 5,
                "placeholder": "What happened? What were you trying to do? Any error messages?",
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not Category.objects.exists():
            return


class AssignTicketForm(forms.Form):
    technician = forms.ModelChoiceField(
        queryset=None, required=False, empty_label="— Unassigned —",
        label="Assign to technician",
    )

    def __init__(self, *args, **kwargs):
        from django.contrib.auth.models import User
        super().__init__(*args, **kwargs)
        self.fields["technician"].queryset = User.objects.filter(
            profile__role="technician"
        ).order_by("first_name")


class TicketUpdateForm(forms.Form):
    status = forms.ChoiceField(choices=Ticket.STATUS_CHOICES)
    note = forms.CharField(
        required=False, widget=forms.Textarea(attrs={"rows": 3, "placeholder": "Add a resolution note (optional)"})
    )


class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ["text"]
        widgets = {"text": forms.Textarea(attrs={"rows": 2, "placeholder": "Add a note..."})}


# ----------------------------------------------------------------
# member registration & management (administrator only)
# ----------------------------------------------------------------
from django.contrib.auth.validators import UnicodeUsernameValidator

username_validator = UnicodeUsernameValidator()


class RegisterMemberForm(forms.Form):
    first_name = forms.CharField(max_length=150, label="First name")
    last_name = forms.CharField(max_length=150, label="Last name")
    email = forms.EmailField(label="Email address")
    username = forms.CharField(
        max_length=150, validators=[username_validator],
        help_text="Letters, digits, and @/./+/-/_ only.",
    )
    role = forms.ChoiceField(choices=Profile.ROLE_CHOICES)
    department = forms.ModelChoiceField(queryset=Department.objects.all(), required=False)

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError("That username is already taken. Please choose another.")
        return username

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email address already exists.")
        return email

    def save(self):
        first_name = self.cleaned_data["first_name"].strip()
        last_name = self.cleaned_data["last_name"].strip()
        email = self.cleaned_data["email"]
        username = self.cleaned_data["username"]

        user = User.objects.create_user(
            username=username, email=email, password=DEFAULT_PASSWORD,
            first_name=first_name, last_name=last_name,
        )
        role = self.cleaned_data["role"]
        Profile.objects.update_or_create(
            user=user,
            defaults={
                "role": role,
                "department": self.cleaned_data["department"],
                "must_change_password": True,
            },
        )
        if role == Profile.ROLE_ADMIN:
            user.is_staff = True
            user.save(update_fields=["is_staff"])
        return user


class MemberEditForm(forms.Form):
    """Used by an administrator to edit another member's role/department/active status."""
    role = forms.ChoiceField(choices=Profile.ROLE_CHOICES)
    department = forms.ModelChoiceField(queryset=Department.objects.all(), required=False)
    is_active = forms.BooleanField(required=False, label="Account active")


class ProfileEditForm(forms.Form):
    """Used by a member to edit their own personal information and avatar."""
    first_name = forms.CharField(max_length=150, label="First name")
    last_name = forms.CharField(max_length=150, label="Last name")
    email = forms.EmailField(label="Email address")
    avatar = forms.ImageField(required=False, label="Profile picture")

    def __init__(self, *args, user=None, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        qs = User.objects.filter(email__iexact=email)
        if self.user:
            qs = qs.exclude(pk=self.user.pk)
        if qs.exists():
            raise forms.ValidationError("Another account is already using this email address.")
        return email

    def save(self):
        self.user.first_name = self.cleaned_data["first_name"].strip()
        self.user.last_name = self.cleaned_data["last_name"].strip()
        self.user.email = self.cleaned_data["email"]
        self.user.save()
        avatar = self.cleaned_data.get("avatar")
        if avatar:
            self.user.profile.avatar = avatar
            self.user.profile.save(update_fields=["avatar"])
        return self.user


class StyledPasswordChangeForm(PasswordChangeForm):
    """Django's built-in PasswordChangeForm already validates the old
    password is correct and that the two new-password fields match,
    with clear error messages — this subclass just exists so we can
    tag the fields for consistent template rendering if needed."""
    pass


# ----------------------------------------------------------------
# self-service employee registration (public, no admin needed)
# ----------------------------------------------------------------
class SelfRegisterForm(forms.Form):
    """Public self-registration for county employees. Role is always
    'employee' — technician and administrator accounts are still created
    by an administrator from the Members page, so this form can't be used
    to self-assign elevated access."""
    first_name = forms.CharField(max_length=150, label="First name")
    last_name = forms.CharField(max_length=150, label="Last name")
    email = forms.EmailField(label="Email address")
    username = forms.CharField(
        max_length=150, validators=[username_validator],
        help_text="Letters, digits, and @/./+/-/_ only. This is what you'll sign in with.",
    )
    department = forms.ModelChoiceField(queryset=Department.objects.all(), required=False)
    password1 = forms.CharField(label="Password", widget=forms.PasswordInput)
    password2 = forms.CharField(label="Confirm password", widget=forms.PasswordInput)

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError("That username is already taken. Please choose another.")
        return username

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email address already exists. Try signing in, or use 'Forgot password'.")
        return email

    def clean_password1(self):
        password1 = self.cleaned_data.get("password1")
        if password1:
            password_validation.validate_password(password1)
        return password1

    def clean(self):
        cleaned = super().clean()
        p1, p2 = cleaned.get("password1"), cleaned.get("password2")
        if p1 and p2 and p1 != p2:
            self.add_error("password2", "The two password fields didn't match.")
        return cleaned

    def save(self):
        first_name = self.cleaned_data["first_name"].strip()
        last_name = self.cleaned_data["last_name"].strip()
        user = User.objects.create_user(
            username=self.cleaned_data["username"], email=self.cleaned_data["email"],
            password=self.cleaned_data["password1"], first_name=first_name, last_name=last_name,
        )
        Profile.objects.create(
            user=user, role=Profile.ROLE_EMPLOYEE,
            department=self.cleaned_data["department"], must_change_password=False,
        )
        return user
