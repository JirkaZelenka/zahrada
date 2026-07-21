from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin


class OwnerRequiredMixin(LoginRequiredMixin):
    owner_field = 'owner'

    def get_queryset(self):
        qs = super().get_queryset()
        return qs.filter(**{self.owner_field: self.request.user})


class OwnerObjectMixin(OwnerRequiredMixin):
    def get_object(self, queryset=None):
        obj = super().get_object(queryset)
        owner = getattr(obj, self.owner_field, None)
        if owner is None and hasattr(obj, 'plant'):
            owner = obj.plant.owner
        if owner is None and hasattr(obj, 'location'):
            owner = obj.location.owner
        if owner is None and hasattr(obj, 'layout'):
            owner = obj.layout.location.owner
        if owner != self.request.user:
            from django.core.exceptions import PermissionDenied
            raise PermissionDenied
        return obj
