from django.contrib import admin
from django.contrib.auth import get_user_model

# Route account writes through the portal so resets and deactivation revoke sessions.
admin.site.unregister(get_user_model())
