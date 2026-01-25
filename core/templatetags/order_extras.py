from django import template

register = template.Library()

@register.filter
def sum_order_items(items):
    total = 0
    for item in items:
        if item.food_item and item.food_item.price:
            total += item.food_item.price * item.quantity
    return total
