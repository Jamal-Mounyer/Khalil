from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.utils import timezone
from datetime import timedelta

from accounts.models import CustomUser
from chat.models import GroupChat, GroupSettings, GroupMember
from course_api.models import Course, CourseElement


class Command(BaseCommand):
    help = 'Seeds the database with default data'

    def handle(self, *args, **options):
        self.stdout.write('Starting database seeding...')
        
        self.create_groups()
        self.create_admin_account()
        self.create_normal_users()
        self.create_group_chats()
        self.create_courses()
        
        self.stdout.write(self.style.SUCCESS('Database seeding completed successfully!'))

    def create_groups(self):
        """Create default auth groups with permissions"""
        self.stdout.write('Creating auth groups...')
        
        groups_data = [
            {'name': 'User', 'permissions': ['add_report']},
            {'name': 'Certified_user', 'permissions': []},
            {'name': 'Normal_user', 'permissions': []},
            {'name': 'Admin_user', 'permissions': []},
        ]
        
        for group_data in groups_data:
            group, created = Group.objects.get_or_create(name=group_data['name'])
            if created:
                self.stdout.write(f'  Created group: {group_data["name"]}')
            
            # Add permissions
            if group_data['permissions']:
                from report_api.models import Report
                content_type = ContentType.objects.get_for_model(Report)
                
                for perm_codename in group_data['permissions']:
                    perm, created = Permission.objects.get_or_create(
                        codename=perm_codename,
                        content_type=content_type,
                        defaults={
                            'name': f'Can {perm_codename} report',
                        }
                    )
                    group.permissions.add(perm)
                    if created:
                        self.stdout.write(f'    Added {perm_codename} permission to {group_data["name"]}')

    def create_admin_account(self):
        """Create default admin account"""
        self.stdout.write('Creating admin account...')
        
        admin_data = {
            'email': 'admin@gmail.com',
            'username': 'admin',
            'password': 'Password@123',
            'first_name': 'Admin',
            'mid_name': 'User',
            'last_name': 'Account',
            'gender': 'm',
            'dob': timezone.now().date() - timedelta(days=365*30),
            'phone_number': '0795045529',
        }
        
        if not CustomUser.objects.filter(username=admin_data['username']).exists():
            admin = CustomUser.objects.create_superuser(**admin_data)
            self.stdout.write(f'  Created admin account: {admin.username}')
        else:
            self.stdout.write(f'  Admin account already exists')

    def create_normal_users(self):
        """Create default normal user accounts"""
        self.stdout.write('Creating normal user accounts...')
        
        users_data = [
            {
                'email': 'user1@example.com',
                'username': 'user1',
                'password': 'password123',
                'first_name': 'User',
                'mid_name': 'One',
                'last_name': 'Account',
                'gender': 'm',
                'dob': timezone.now().date() - timedelta(days=365*25),
                'phone_number': '+1234567891',
                'role': 'nu'
            },
            {
                'email': 'user2@example.com',
                'username': 'user2',
                'password': 'password123',
                'first_name': 'User',
                'mid_name': 'Two',
                'last_name': 'Account',
                'gender': 'f',
                'dob': timezone.now().date() - timedelta(days=365*22),
                'phone_number': '+1234567892',
                'role': 'nu'
            },
            {
                'email': 'user3@example.com',
                'username': 'user3',
                'password': 'password123',
                'first_name': 'User',
                'mid_name': 'Three',
                'last_name': 'Account',
                'gender': 'm',
                'dob': timezone.now().date() - timedelta(days=365*28),
                'phone_number': '+1234567893',
                'role': 'cu'
            },
        ]
        
        for user_data in users_data:
            if not CustomUser.objects.filter(username=user_data['username']).exists():
                user = CustomUser.objects.create_user(**user_data)
                self.stdout.write(f'  Created user: {user.username}')
            else:
                self.stdout.write(f'  User {user_data["username"]} already exists')

    def create_group_chats(self):
        """Create default group chats"""
        self.stdout.write('Creating group chats...')
        
        # Get admin user for created_by
        admin_user = CustomUser.objects.filter(username='admin').first()
        
        group_chats_data = [
            {
                'group_name': 'General Discussion',
                'type': 'group',
                'created_by': admin_user,
            },
            {
                'group_name': 'Islamic Learning',
                'type': 'group',
                'created_by': admin_user,
            },
            {
                'group_name': 'New Muslims Support',
                'type': 'group',
                'created_by': admin_user,
            },
        ]
        
        for chat_data in group_chats_data:
            group_chat, created = GroupChat.objects.get_or_create(
                group_name=chat_data['group_name'],
                defaults={
                    'type': chat_data['type'],
                    'created_by': chat_data['created_by'],
                }
            )
            
            if created:
                # Create group settings
                GroupSettings.objects.create(group=group_chat)
                
                # Add admin as member
                if admin_user:
                    GroupMember.objects.get_or_create(
                        user=admin_user,
                        chat=group_chat,
                        defaults={'role': 'group admin'}
                    )
                
                self.stdout.write(f'  Created group chat: {group_chat.group_name}')
            else:
                self.stdout.write(f'  Group chat already exists: {chat_data["group_name"]}')

    def create_courses(self):
        """Create default courses with elements"""
        self.stdout.write('Creating courses...')
        
        courses_data = [
            {
                'title': 'Introduction to Islam',
                'description': 'A comprehensive introduction to the basic teachings of Islam.',
                'elements': [
                    {
                        'title': 'What is Islam?',
                        'type': 'video',
                        'url': 'https://example.com/videos/what-is-islam.mp4',
                        'duration': timedelta(minutes=15),
                        'position_index': 1,
                        'brief_description': 'An overview of the religion of Islam.'
                    },
                    {
                        'title': 'The Five Pillars',
                        'type': 'video',
                        'url': 'https://example.com/videos/five-pillars.mp4',
                        'duration': timedelta(minutes=20),
                        'position_index': 2,
                        'brief_description': 'Understanding the five pillars of Islam.'
                    },
                    {
                        'title': 'Declaration of Faith',
                        'type': 'audio',
                        'url': 'https://example.com/audio/shahada.mp3',
                        'duration': timedelta(minutes=5),
                        'position_index': 3,
                        'brief_description': 'The Shahada - declaration of faith.'
                    },
                    {
                        'title': 'Basic Islamic Teachings',
                        'type': 'document',
                        'url': 'https://example.com/docs/basic-teachings.pdf',
                        'duration': None,
                        'position_index': 4,
                        'brief_description': 'PDF document on basic Islamic teachings.'
                    },
                    {
                        'title': 'Quiz: Introduction to Islam',
                        'type': 'quiz',
                        'url': 'https://example.com/quizzes/intro-islam-quiz',
                        'duration': timedelta(minutes=10),
                        'position_index': 5,
                        'brief_description': 'Test your knowledge of the introduction.'
                    },
                ]
            },
            {
                'title': 'Quran Studies',
                'description': 'Learn about the Quran, its teachings, and how to recite it.',
                'elements': [
                    {
                        'title': 'Introduction to the Quran',
                        'type': 'video',
                        'url': 'https://example.com/videos/quran-intro.mp4',
                        'duration': timedelta(minutes=25),
                        'position_index': 1,
                        'brief_description': 'Overview of the holy Quran.'
                    },
                    {
                        'title': 'Arabic Alphabet',
                        'type': 'video',
                        'url': 'https://example.com/videos/arabic-alphabet.mp4',
                        'duration': timedelta(minutes=30),
                        'position_index': 2,
                        'brief_description': 'Learning the Arabic alphabet for Quran recitation.'
                    },
                    {
                        'title': 'Basic Recitation Rules',
                        'type': 'audio',
                        'url': 'https://example.com/audio/recitation-rules.mp3',
                        'duration': timedelta(minutes=20),
                        'position_index': 3,
                        'brief_description': 'Tajweed rules for proper recitation.'
                    },
                    {
                        'title': 'Surah Al-Fatiha',
                        'type': 'video',
                        'url': 'https://example.com/videos/surah-fatiha.mp4',
                        'duration': timedelta(minutes=15),
                        'position_index': 4,
                        'brief_description': 'Learn Surah Al-Fatiha with translation.'
                    },
                ]
            },
            {
                'title': 'Islamic History',
                'description': 'Explore the history of Islam and the Prophet Muhammad.',
                'elements': [
                    {
                        'title': 'Life of Prophet Muhammad',
                        'type': 'video',
                        'url': 'https://example.com/videos/prophet-life.mp4',
                        'duration': timedelta(minutes=45),
                        'position_index': 1,
                        'brief_description': 'The biography of Prophet Muhammad (PBUH).'
                    },
                    {
                        'title': 'The Early Muslim Community',
                        'type': 'video',
                        'url': 'https://example.com/videos/early-community.mp4',
                        'duration': timedelta(minutes=30),
                        'position_index': 2,
                        'brief_description': 'The formation of the early Muslim community.'
                    },
                    {
                        'title': 'The Caliphates',
                        'type': 'document',
                        'url': 'https://example.com/docs/caliphates.pdf',
                        'duration': None,
                        'position_index': 3,
                        'brief_description': 'Overview of the Rashidun Caliphates.'
                    },
                ]
            },
            {
                'title': 'Islamic Ethics & Morals',
                'description': 'Learn about Islamic ethics and moral conduct.',
                'elements': [
                    {
                        'title': 'Islamic Morality',
                        'type': 'video',
                        'url': 'https://example.com/videos/islamic-morality.mp4',
                        'duration': timedelta(minutes=20),
                        'position_index': 1,
                        'brief_description': 'Foundation of moral conduct in Islam.'
                    },
                    {
                        'title': 'Character of Prophet Muhammad',
                        'type': 'video',
                        'url': 'https://example.com/videos/prophet-character.mp4',
                        'duration': timedelta(minutes=25),
                        'position_index': 2,
                        'brief_description': 'The exemplary character of the Prophet.'
                    },
                    {
                        'title': 'Ethics in Daily Life',
                        'type': 'audio',
                        'url': 'https://example.com/audio/daily-ethics.mp3',
                        'duration': timedelta(minutes=15),
                        'position_index': 3,
                        'brief_description': 'Applying Islamic ethics in everyday life.'
                    },
                ]
            },
        ]
        
        for course_data in courses_data:
            course, created = Course.objects.get_or_create(
                title=course_data['title'],
                defaults={
                    'description': course_data['description'],
                }
            )
            
            if created:
                self.stdout.write(f'  Created course: {course.title}')
                
                # Create course elements
                for element_data in course_data['elements']:
                    CourseElement.objects.create(
                        course=course,
                        title=element_data['title'],
                        type=element_data['type'],
                        url=element_data['url'],
                        duration=element_data['duration'],
                        position_index=element_data['position_index'],
                        brief_description=element_data['brief_description'],
                    )
                    self.stdout.write(f'    Added element: {element_data["title"]}')
            else:
                self.stdout.write(f'  Course already exists: {course_data["title"]}')