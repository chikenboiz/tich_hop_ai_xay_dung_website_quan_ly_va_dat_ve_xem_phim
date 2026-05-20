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
