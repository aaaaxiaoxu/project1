from django.core.management.base import BaseCommand
from apps.users.models import User

class Command(BaseCommand):
    help = '创建初始测试账号'

    def handle(self, *args, **options):
        users_data = [
            {
                'username': 'admin',
                'password': 'admin123',
                'email': 'admin@campus.edu',
                'nickname': '管理员',
                'is_staff': True,
                'is_superuser': True,
            },
            {
                'username': 'test',
                'password': 'test123',
                'email': 'test@campus.edu',
                'nickname': '测试用户',
                'balance': 1000,
            },
            {
                'username': 'seller',
                'password': 'seller123',
                'email': 'seller@campus.edu',
                'nickname': '卖家小明',
                'school': '清华大学',
                'balance': 500,
            },
            {
                'username': 'buyer',
                'password': 'buyer123',
                'email': 'buyer@campus.edu',
                'nickname': '买家小红',
                'school': '北京大学',
                'balance': 2000,
            },
        ]

        for user_data in users_data:
            username = user_data['username']
            if not User.objects.filter(username=username).exists():
                User.objects.create_user(**user_data)
                self.stdout.write(self.style.SUCCESS(f'创建用户: {username}'))
            else:
                self.stdout.write(f'用户已存在: {username}')

        self.stdout.write(self.style.SUCCESS('初始账号创建完成！'))
        self.stdout.write('=' * 50)
        self.stdout.write('账号列表:')
        self.stdout.write('  admin / admin123 (管理员)')
        self.stdout.write('  test / test123 (测试用户)')
        self.stdout.write('  seller / seller123 (卖家)')
        self.stdout.write('  buyer / buyer123 (买家)')
