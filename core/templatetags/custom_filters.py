from django import template

register = template.Library()

@register.filter
def multiply(value, arg):
    try:
        return float(value) * float(arg)
    except:
        return ''


@register.filter
def sum_total(cartitems):
    total = 0
    for item in cartitems:
        try:
            total += item.quantity * item.food_item.price
        except:
            continue
    return total


@register.filter
def all_done(item_list):
    return all(item.status == 'done' for item in item_list)


@register.filter
def sum_order_items(items):
    total = 0
    for item in items:
        if item.food_item and item.food_item.price:
            total += item.food_item.price * item.quantity
    return total
