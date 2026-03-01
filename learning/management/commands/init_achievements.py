from django.core.management.base import BaseCommand
from learning.models import Achievement

class Command(BaseCommand):
    help = '初始化系统成就数据'

    def handle(self, *args, **options):
        achievements = [
            {
                'name': '初学入门',
                'description': '完成第一个知识点的学习',
                'icon': 'fas fa-star',
                'category': 'knowledge',
                'requirement': {'type': 'completed_points', 'value': 1},
                'points': 10
            },
            {
                'name': '学习达人',
                'description': '完成10个知识点的学习',
                'icon': 'fas fa-graduation-cap',
                'category': 'knowledge',
                'requirement': {'type': 'completed_points', 'value': 10},
                'points': 50
            },
            {
                'name': '知识大师',
                'description': '完成50个知识点的学习',
                'icon': 'fas fa-book-reader',
                'category': 'knowledge',
                'requirement': {'type': 'completed_points', 'value': 50},
                'points': 100
            },
            {
                'name': '初次答题',
                'description': '完成第一道编程题',
                'icon': 'fas fa-code',
                'category': 'practice',
                'requirement': {'type': 'submissions', 'value': 1},
                'points': 10
            },
            {
                'name': '答题能手',
                'description': '完成10道编程题',
                'icon': 'fas fa-laptop-code',
                'category': 'practice',
                'requirement': {'type': 'correct_submissions', 'value': 10},
                'points': 50
            },
            {
                'name': '编程高手',
                'description': '完成50道编程题',
                'icon': 'fas fa-code-branch',
                'category': 'practice',
                'requirement': {'type': 'correct_submissions', 'value': 50},
                'points': 100
            },
            {
                'name': '连续学习1天',
                'description': '连续学习1天',
                'icon': 'fas fa-fire',
                'category': 'streak',
                'requirement': {'type': 'learning_streak', 'value': 1},
                'points': 5
            },
            {
                'name': '连续学习7天',
                'description': '连续学习7天',
                'icon': 'fas fa-calendar-week',
                'category': 'streak',
                'requirement': {'type': 'learning_streak', 'value': 7},
                'points': 35
            },
            {
                'name': '连续学习30天',
                'description': '连续学习30天',
                'icon': 'fas fa-fire-alt',
                'category': 'streak',
                'requirement': {'type': 'learning_streak', 'value': 30},
                'points': 150
            },
            {
                'name': '完美正确率',
                'description': '答题正确率达到100%',
                'icon': 'fas fa-check-circle',
                'category': 'practice',
                'requirement': {'type': 'accuracy', 'value': 100},
                'points': 50
            },
            {
                'name': '高正确率',
                'description': '答题正确率达到80%以上',
                'icon': 'fas fa-medal',
                'category': 'practice',
                'requirement': {'type': 'accuracy_threshold', 'value': 80},
                'points': 30
            },
            {
                'name': '学习时长1小时',
                'description': '累计练习时长达到1小时',
                'icon': 'fas fa-clock',
                'category': 'practice',
                'requirement': {'type': 'total_duration', 'value': 60},
                'points': 20
            },
            {
                'name': '学习时长10小时',
                'description': '累计练习时长达到10小时',
                'icon': 'fas fa-hourglass-half',
                'category': 'practice',
                'requirement': {'type': 'total_duration', 'value': 600},
                'points': 100
            },
            {
                'name': '多语言学习者',
                'description': '学习2种不同的编程语言',
                'icon': 'fas fa-globe',
                'category': 'knowledge',
                'requirement': {'type': 'languages', 'value': 2},
                'points': 30
            },
            {
                'name': '全栈工程师',
                'description': '学习3种不同的编程语言',
                'icon': 'fas fa-globe-americas',
                'category': 'knowledge',
                'requirement': {'type': 'languages', 'value': 3},
                'points': 60
            }
        ]

        created_count = 0
        for ach_data in achievements:
            achievement, created = Achievement.objects.get_or_create(
                name=ach_data['name'],
                defaults=ach_data
            )
            if created:
                created_count += 1

        self.stdout.write(
            self.style.SUCCESS(f'成功创建 {created_count} 个成就！')
        )
