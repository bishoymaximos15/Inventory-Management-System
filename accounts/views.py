from django.contrib import messages
from django.contrib.auth import login
from django.shortcuts import redirect, render

from .forms import SignUpForm
from .models import UserProfile


def signup(request):
    if request.user.is_authenticated:
        return redirect('dashboard:home')
    form = SignUpForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        UserProfile.objects.create(
            user=user,
            role=UserProfile.Role.CLERK,
            display_name=user.get_full_name(),
        )
        login(request, user)
        messages.success(request, 'Account created.')
        return redirect('dashboard:home')
    return render(request, 'accounts/signup.html', {'form': form})


def profile(request):
    profile = getattr(request.user, 'profile', None)
    return render(request, 'accounts/profile.html', {'profile': profile})
