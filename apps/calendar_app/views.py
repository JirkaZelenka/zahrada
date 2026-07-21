import calendar
from datetime import date

from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import CreateView, DeleteView, ListView, UpdateView

from apps.calendar_app.forms import CalendarTaskForm
from apps.calendar_app.models import CalendarTask
from apps.calendar_app.services.task_service import (
    complete_task,
    create_next_repeat,
    get_month_tasks,
)
from apps.core.mixins import OwnerObjectMixin, OwnerRequiredMixin
from apps.plants.models import Plant


class CalendarView(LoginRequiredMixin, ListView):
    model = CalendarTask
    template_name = 'calendar/calendar.html'
    context_object_name = 'tasks'

    def get_queryset(self):
        year = int(self.request.GET.get('year', date.today().year))
        month = int(self.request.GET.get('month', date.today().month))
        self.year = year
        self.month = month
        return get_month_tasks(self.request.user, year, month)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['year'] = self.year
        ctx['month'] = self.month
        ctx['month_name'] = [
            '', 'Leden', 'Únor', 'Březen', 'Duben', 'Květen', 'Červen',
            'Červenec', 'Srpen', 'Září', 'Říjen', 'Listopad', 'Prosinec',
        ][self.month]
        tasks_by_day = {}
        for task in self.object_list:
            tasks_by_day.setdefault(task.due_date.day, []).append(task)
        cal = calendar.Calendar(firstweekday=0)
        weeks_with_tasks = []
        for week in cal.monthdayscalendar(self.year, self.month):
            week_data = []
            for day in week:
                week_data.append({
                    'day': day,
                    'tasks': tasks_by_day.get(day, []) if day else [],
                })
            weeks_with_tasks.append(week_data)
        ctx['weeks'] = weeks_with_tasks
        if self.month == 1:
            ctx['prev_month'] = (self.year - 1, 12)
            ctx['next_month'] = (self.year, 2)
        elif self.month == 12:
            ctx['prev_month'] = (self.year, 11)
            ctx['next_month'] = (self.year + 1, 1)
        else:
            ctx['prev_month'] = (self.year, self.month - 1)
            ctx['next_month'] = (self.year, self.month + 1)
        return ctx


class TaskCreateView(LoginRequiredMixin, CreateView):
    model = CalendarTask
    form_class = CalendarTaskForm
    template_name = 'calendar/task_form.html'
    success_url = reverse_lazy('calendar:index')

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        form.fields['plant'].queryset = Plant.objects.filter(
            owner=self.request.user, alive=True
        )
        return form

    def form_valid(self, form):
        form.instance.owner = self.request.user
        return super().form_valid(form)


class TaskUpdateView(OwnerObjectMixin, UpdateView):
    model = CalendarTask
    form_class = CalendarTaskForm
    template_name = 'calendar/task_form.html'
    success_url = reverse_lazy('calendar:index')

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        form.fields['plant'].queryset = Plant.objects.filter(
            owner=self.request.user, alive=True
        )
        return form


class TaskDeleteView(OwnerObjectMixin, DeleteView):
    model = CalendarTask
    template_name = 'calendar/task_confirm_delete.html'
    success_url = reverse_lazy('calendar:index')

    def form_valid(self, form):
        self.object.soft_delete()
        return redirect(self.success_url)


class TaskCompleteView(OwnerObjectMixin, View):
    model = CalendarTask

    def post(self, request, pk):
        task = CalendarTask.objects.get(pk=pk, owner=request.user)
        complete_task(task)
        create_next_repeat(task)
        return redirect('calendar:index')
