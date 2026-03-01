from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from accounts.models import User

@login_required
def admin_dashboard(request):
    if request.user.role != User.ADMIN:
        from django.contrib import messages
        from django.shortcuts import redirect
        messages.error(request, '没有访问权限')
        return redirect('home')
    return render(request, 'admin_panel/dashboard.html')