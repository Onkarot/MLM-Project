from django.db import transaction
from django.db.models import F
from .models import User, Commission
from decimal import Decimal
from django.core.exceptions import ValidationError

COMMISSION_STRUCTURE = {
    1: Decimal('0.25'), # 25% for Level 1 (Direct Referrer)
    2: Decimal('0.18'), # 18% for Level 2
    3: Decimal('0.12'), # 12% for Level 3
    4: Decimal('0.07'), # 7% for Level 4
    5: Decimal('0.03'), # 3% for Level 5
}

@transaction.atomic
def distribute_commission(new_user):
    """
    Distributes commission to up to 5 uplines atomically.
    Checks for circular referrals.
    """
    
    current_upline = new_user.referrer
    registration_amount = new_user.tier_amount
    
    upline_chain_ids = {new_user.id} 

    for level in range(1, 6):
        if not current_upline:
            break

        if current_upline.id in upline_chain_ids:
            raise ValidationError("Circular referral detected. Transaction rolled back.")
        upline_chain_ids.add(current_upline.id)
            
        percentage = COMMISSION_STRUCTURE.get(level)
        if percentage is None:
            break 

        commission_amount = Decimal(registration_amount) * percentage
        
        User.objects.filter(pk=current_upline.pk).update(
            wallet_balance=F('wallet_balance') + commission_amount
        )
        

        Commission.objects.create(
            recipient=current_upline,
            source_user=new_user,
            amount=commission_amount,
            percentage=percentage * 100, # Store as percentage for record clarity
            level=level,
            registration_amount=registration_amount
        )
        
        current_upline = current_upline.referrer