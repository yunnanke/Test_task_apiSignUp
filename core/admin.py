from django.contrib import admin

from .models import AccessRule, BusinessElement, Role, UserAccount, UserSession

admin.site.register(Role)
admin.site.register(BusinessElement)
admin.site.register(AccessRule)
admin.site.register(UserAccount)
admin.site.register(UserSession)
