from rest_framework.response import Response
from rest_framework import status

def success_response(data=None, message='操作成功', code=200):
    return Response({
        'code': code,
        'message': message,
        'data': data
    }, status=status.HTTP_200_OK)

def error_response(message='操作失败', code=400, data=None):
    return Response({
        'code': code,
        'message': message,
        'data': data
    }, status=status.HTTP_400_BAD_REQUEST)

def paginated_response(paginator, items, serializer_class):
    return Response({
        'code': 200,
        'message': '获取成功',
        'data': {
            'total': paginator.count,
            'page': paginator.page.number,
            'page_size': paginator.page.paginator.per_page,
            'items': serializer_class(items, many=True).data
        }
    })
