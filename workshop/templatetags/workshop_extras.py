from django import template

register = template.Library()

@register.filter
def production_status(order):
    if order.status != 'SUBMITTED':
        return order.get_status_display()

    if not order.ready_at:
        return 'В изпълнение'

    if order.workshop_materials.filter(
        stage__is_delivered=False,
    ).exists():
        return 'Готова за получаване'

    return 'Предадена'