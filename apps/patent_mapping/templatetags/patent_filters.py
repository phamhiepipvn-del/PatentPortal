from django import template

register = template.Library()


@register.filter
def get_item(dictionary, key):
    return dictionary.get(key, "")


@register.filter
def diff_at(diff_list, row_idx):
    try:
        return diff_list[row_idx]
    except (IndexError, TypeError):
        return []
