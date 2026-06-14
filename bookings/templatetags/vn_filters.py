from django import template
import locale

register = template.Library()

@register.filter(name='vn_currency')
def vn_currency(value):
    try:
        # Chuyển thành số nguyên
        amount = int(float(value))
        # Định dạng với dấu chấm phân cách hàng nghìn
        return "{:,}".format(amount).replace(",", ".")
    except (ValueError, TypeError):
        return value

@register.filter(name='to_points')
def to_points(value):
    try:
        return int(float(value) / 1000)
    except (ValueError, TypeError):
        return 0

@register.filter(name='subtract')
def subtract(value, arg):
    try:
        return int(value) - int(arg)
    except (ValueError, TypeError):
        return 0

@register.filter(name='percentage')
def percentage(value, total):
    try:
        return min(100, max(0, int((float(value) / float(total)) * 100)))
    except (ValueError, TypeError, ZeroDivisionError):
        return 0
