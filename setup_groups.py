import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from core.models import Request, Approval

# Create Level 1 Approvers group
level1_group, created = Group.objects.get_or_create(name='Level 1 Approvers')
if created:
    print("Created Level 1 Approvers group")

# Create Level 2 Approvers group
level2_group, created = Group.objects.get_or_create(name='Level 2 Approvers')
if created:
    print("Created Level 2 Approvers group")

# Add permissions to groups
request_ct = ContentType.objects.get_for_model(Request)
approval_ct = ContentType.objects.get_for_model(Approval)

# Level 1 approvers can view and approve requests
permissions = Permission.objects.filter(
    content_type__in=[request_ct, approval_ct],
    codename__in=['view_request', 'change_request', 'view_approval']
)
level1_group.permissions.set(permissions)

# Level 2 approvers have full permissions
permissions = Permission.objects.filter(
    content_type__in=[request_ct, approval_ct]
)
level2_group.permissions.set(permissions)

print("Groups and permissions set up successfully!")