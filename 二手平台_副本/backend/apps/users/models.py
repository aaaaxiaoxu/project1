from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    avatar = models.ImageField(upload_to='avatars/', null=True, blank=True, verbose_name='头像')
    nickname = models.CharField(max_length=50, null=True, blank=True, verbose_name='昵称')
    phone = models.CharField(max_length=20, null=True, blank=True, verbose_name='手机号')
    student_id = models.CharField(max_length=20, null=True, blank=True, verbose_name='学号')
    school = models.CharField(max_length=100, null=True, blank=True, verbose_name='学校')
    balance = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name='余额')
    
    class Meta:
        db_table = 'users_user'
        verbose_name = '用户'
        verbose_name_plural = verbose_name
        ordering = ['-id']
    
    def __str__(self):
        return self.username
    
    @property
    def avatar_url(self):
        if self.avatar:
            return self.avatar.url
        return None
