from django.shortcuts import render, redirect, get_object_or_404
from django.db import transaction, IntegrityError
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from .forms import UserRegistrationForm
from .logic import distribute_commission
from .models import User

# --- 1. User Registration View ---
def home_view(request):
    if request.user.is_authenticated:
        return redirect('downline_tree_self')
    return redirect('register')

def register_view(request):
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            try:
                with transaction.atomic():
                    # 1. Save the new user
                    new_user = form.save(commit=True)
                    
                    # 2. Commission Distribution
                    distribute_commission(new_user) 
                
                messages.success(request, 'Registration successful. Commission distributed to uplines.')
                return redirect('login')
            
            except ValidationError as e:
                error_message = ', '.join([str(err) for sublist in e.message_dict.values() for err in sublist]) if hasattr(e, 'message_dict') else e.message
                messages.error(request, f"Registration failed due to validation: {error_message}")
            except IntegrityError:
                messages.error(request, "Registration failed: A user with this email or phone number already exists.")
            except Exception as e:
                messages.error(request, f"An unexpected error occurred: {e}")
                
    else:
        initial_data = {}
        if 'ref' in request.GET:
            initial_data['referral_code'] = request.GET['ref']
        form = UserRegistrationForm(initial=initial_data)
        
    return render(request, 'mlm/register.html', {'form': form})

# --- 2. Downline Tree Recursive Logic ---

def get_downline_recursive(user, max_level=3, current_level=1):
    if current_level > max_level:
        return []
    
    downline_members = user.downlines.all()
    
    tree_data = []
    for member in downline_members:
        member_data = {
            'id': member.id,
            'full_name': member.full_name,
            'email': member.email,
            'rank': member.rank,
            'level': current_level,
            'children': get_downline_recursive(member, max_level, current_level + 1)
        }
        tree_data.append(member_data)
        
    return tree_data

@login_required
def downline_tree_view(request, user_id=None):
    if user_id:
        user_to_show = get_object_or_404(User, pk=user_id)
    else:
        user_to_show = request.user
        
    total_earnings = request.user.wallet_balance

    downline_tree = get_downline_recursive(user_to_show, max_level=3)
    
    context = {
        'tree_root_user': user_to_show,
        'downline_tree': downline_tree,
        'total_earnings': total_earnings,
        'is_self_root': user_to_show == request.user,
    }
    return render(request, 'mlm/downline_tree.html', context)