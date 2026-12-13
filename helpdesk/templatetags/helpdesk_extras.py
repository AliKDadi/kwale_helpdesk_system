from django import template

register = template.Library()


@register.filter
def status_class(status):
    """'In Progress' -> 'inprogress' to match the .status-* CSS classes."""
    return (status or "").lower().replace(" ", "")


@register.filter
def priority_dot(priority):
    return {"Critical": "crit", "High": "high", "Medium": "med", "Low": "low"}.get(priority, "med")
