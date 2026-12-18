from django.core.paginator import Paginator


def paginate_queryset(queryset, page_number, per_page):
    """Return a Paginator page object for the given queryset."""
    paginator = Paginator(queryset, per_page)
    return paginator.get_page(page_number)
