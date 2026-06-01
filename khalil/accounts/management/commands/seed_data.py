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
                'title': 'The Testimony of Faith (Shahada)',
                'description': 'Learn about the first pillar of Islam: the declaration of faith (Shahada), its meaning, requirements, and spiritual significance.',
                'elements': [
                    {
                        'title': 'How do I take the Shahadah? - New Muslim Q&A',
                        'type': 'video',
                        'url': 'https://youtu.be/8VD4uUNjWXU?si=mChC9MzqkGVMMs2P',
                        'duration': timedelta(minutes=6, seconds=23),
                        'position_index': 1,
                        'brief_description': 'An introductory session answering common questions for new Muslims on how to take the Shahadah (testimony of faith) by Islamwise.'
                    },
                    {
                        'title': 'How to Say the Shahada - To Becoming a Muslim',
                        'type': 'video',
                        'url': 'https://youtu.be/SsXHcObCLJw?si=otMARHJxPMFGIm6Q',
                        'duration': timedelta(minutes=1, seconds=20),
                        'position_index': 2,
                        'brief_description': 'A beautifully animated step-by-step guide explaining how to pronounce and say the Shahada in Arabic and English.'
                    },
                    {
                        'title': 'Why Do We Make the Shahadah (Testimony of Faith)? | 5 Pillars Made Plain',
                        'type': 'video',
                        'url': 'https://youtu.be/Zpu0ihnsyg4?si=wPY6GfGTu2iHrCmF',
                        'duration': timedelta(minutes=4, seconds=46),
                        'position_index': 3,
                        'brief_description': "Sh. Abdullah Oduro discusses his journey to Islam and explains the deep spiritual importance of declaring one's faith via the Shahadah."
                    },
                ]
            },
            {
                'title': 'The Concept of Hijab in Islam',
                'description': 'Understanding modesty and spiritual significance of Hijab in Islam.',
                'elements': [
                    {
                        'title': 'The Concept of Hijab in Islam - Lesson 1 (English)',
                        'type': 'video',
                        'url': 'https://youtu.be/mw5BYaoGmC8?si=3Q09lDloVViwjWJD',
                        'duration': timedelta(minutes=15),
                        'position_index': 1,
                        'brief_description': 'Understanding modesty and spiritual significance of Hijab in Islam - Lesson 1 (English).'
                    },
                    {
                        'title': 'The Concept of Hijab in Islam - Lesson 2 (English)',
                        'type': 'video',
                        'url': 'https://youtu.be/lvAYCU2-E2o?si=Q5FBWwhytMWkmC8D',
                        'duration': timedelta(minutes=12),
                        'position_index': 2,
                        'brief_description': 'Understanding modesty and spiritual significance of Hijab in Islam - Lesson 2 (English).'
                    },
                ]
            },
            {
                'title': 'Ritual Purification (Wudu)',
                'description': 'Learn how to perform the ritual purification (Wudu) in the prophetic manner.',
                'elements': [
                    {
                        'title': '1 - How to make Wudu: The intention of wudhu',
                        'type': 'video',
                        'url': 'https://youtu.be/87kStHDV8G0',
                        'duration': timedelta(minutes=1, seconds=1),
                        'position_index': 1,
                        'brief_description': 'Understanding the importance of making a sincere intention (Niyyah) before performing Wudu.'
                    },
                    {
                        'title': '2 - How to make Wudu: The obligatory acts of wudhu',
                        'type': 'video',
                        'url': 'https://youtu.be/dcr9q0mPC28',
                        'duration': timedelta(minutes=1, seconds=43),
                        'position_index': 2,
                        'brief_description': 'Overview of the four main pillars and obligatory acts of Wudu.'
                    },
                    {
                        'title': '3 - How to make Wudu: Sunnah to use the miswak, and men and women are equal in wudhu',
                        'type': 'video',
                        'url': 'https://youtu.be/cgYJICpGye8',
                        'duration': timedelta(minutes=1, seconds=0),
                        'position_index': 3,
                        'brief_description': 'Rulings regarding using the miswak and the equality of men and women in Wudu.'
                    },
                    {
                        'title': '4 - How to make Wudu: From the sunnan of wudhu is to say "bismillah" at the beginning of it',
                        'type': 'video',
                        'url': 'https://youtu.be/My1moyg69lo',
                        'duration': timedelta(seconds=39),
                        'position_index': 4,
                        'brief_description': 'Understanding the Sunnah of saying Bismillah before beginning Wudu.'
                    },
                    {
                        'title': '5 - How to make Wudu: From the sunnah acts of wudhu is washing the hands',
                        'type': 'video',
                        'url': 'https://youtu.be/YZFMsdqu6is',
                        'duration': timedelta(seconds=55),
                        'position_index': 5,
                        'brief_description': 'Understanding the Sunnah of washing the hands three times at the beginning of Wudu.'
                    },
                    {
                        'title': '6 - How to make Wudu: Rinsing mouth & sniffing into nose',
                        'type': 'video',
                        'url': 'https://youtu.be/H4cA-sxLNU0',
                        'duration': timedelta(minutes=1, seconds=42),
                        'position_index': 6,
                        'brief_description': 'Demonstration of the correct way to rinse the mouth (Madmadah) and sniff water into the nose (Istinshaq).'
                    },
                    {
                        'title': '7 - How to make Wudu - Washing the face',
                        'type': 'video',
                        'url': 'https://youtu.be/Ktboev6RNQQ',
                        'duration': timedelta(minutes=1, seconds=55),
                        'position_index': 7,
                        'brief_description': 'Correct boundaries and way to wash the entire face during Wudu.'
                    },
                    {
                        'title': '8 - How to make Wudu: washing the arms and mistakes people do',
                        'type': 'video',
                        'url': 'https://youtu.be/myxJXalzXuY',
                        'duration': timedelta(minutes=1, seconds=39),
                        'position_index': 8,
                        'brief_description': 'How to wash the arms up to the elbows and avoid common mistakes.'
                    },
                    {
                        'title': '9 - How to make Wudu : How to wipe the head in wudhu',
                        'type': 'video',
                        'url': 'https://youtu.be/WUkRJgGhfKM',
                        'duration': timedelta(minutes=1, seconds=23),
                        'position_index': 9,
                        'brief_description': 'Demonstrating the Sunnah way of wiping the entire head once.'
                    },
                    {
                        'title': '10 - How to make Wudu: How to wipe the ears during wudhu',
                        'type': 'video',
                        'url': 'https://youtu.be/PRy4QjyhxhU',
                        'duration': timedelta(minutes=1, seconds=36),
                        'position_index': 10,
                        'brief_description': 'The correct method of wiping the inside and outside of the ears during Wudu.'
                    },
                    {
                        'title': '11 - How to make Wudu: Washing the feet in wudhu',
                        'type': 'video',
                        'url': 'https://youtu.be/NQ5y6x7GfTU',
                        'duration': timedelta(minutes=1, seconds=47),
                        'position_index': 11,
                        'brief_description': 'The correct way of washing the feet up to the ankles and ensuring water reaches between the toes.'
                    },
                    {
                        'title': '12 - How to make Wudu: The order when washing the limbs in wudhu',
                        'type': 'video',
                        'url': 'https://youtu.be/lUCWhnPUJQY',
                        'duration': timedelta(minutes=1, seconds=0),
                        'position_index': 12,
                        'brief_description': 'Understanding the importance of maintaining the correct order and sequence in Wudu.'
                    },
                    {
                        'title': "13 - How to make Wudu: The du'a after wudu and its virtues",
                        'type': 'video',
                        'url': 'https://youtu.be/7GnwQqDY4SY',
                        'duration': timedelta(minutes=2, seconds=24),
                        'position_index': 13,
                        'brief_description': 'Virtues and text of the beautiful supplication (Dua) to recite after completing Wudu.'
                    },
                    {
                        'title': '14 - How to make Wudu: From the mistakes of wudu is wiping the neck',
                        'type': 'video',
                        'url': 'https://youtu.be/nGWFSTO3bRQ',
                        'duration': timedelta(seconds=25),
                        'position_index': 14,
                        'brief_description': 'Clarification regarding wiping the neck during Wudu, which is not from the Sunnah.'
                    },
                    {
                        'title': '15 - How to make Wudu: From the violations of wudhu is wasting water',
                        'type': 'video',
                        'url': 'https://youtu.be/PZG8V9AUpCs',
                        'duration': timedelta(minutes=1, seconds=48),
                        'position_index': 15,
                        'brief_description': 'Practical advice on conserving water and avoiding waste while performing Wudu.'
                    },
                    {
                        'title': '16 - How to make Wudu: From the sunnah is washing every body part three times during wudhu',
                        'type': 'video',
                        'url': 'https://youtu.be/MJs-NffcX0g',
                        'duration': timedelta(minutes=1, seconds=45),
                        'position_index': 16,
                        'brief_description': 'Understanding the Sunnah limits of washing the limbs up to three times.'
                    },
                    {
                        'title': '17 - How to make Wudu: Drying the body parts after wudhu',
                        'type': 'video',
                        'url': 'https://youtu.be/WrVER4-ENxI',
                        'duration': timedelta(seconds=41),
                        'position_index': 17,
                        'brief_description': 'Rulings regarding drying the limbs with a towel after Wudu.'
                    },
                    {
                        'title': '18 - How to make Wudu: Tayammum, when does the person perform Tayammum?',
                        'type': 'video',
                        'url': 'https://youtu.be/NZNh881akyI',
                        'duration': timedelta(minutes=1, seconds=33),
                        'position_index': 18,
                        'brief_description': 'Understanding when dry ablution (Tayammum) is permitted instead of Wudu.'
                    },
                    {
                        'title': '19 - How to make Wudu: How to perform Tayammum',
                        'type': 'video',
                        'url': 'https://youtu.be/Qntio1L3woo',
                        'duration': timedelta(minutes=3, seconds=13),
                        'position_index': 19,
                        'brief_description': 'Demonstration on the correct and simple method to perform Tayammum.'
                    },
                    {
                        'title': '20 - How to make Wudu: A practical explanation on how to wipe over the cast during wudhu',
                        'type': 'video',
                        'url': 'https://youtu.be/xueFA2TA9s8',
                        'duration': timedelta(minutes=2, seconds=37),
                        'position_index': 20,
                        'brief_description': 'Rulings and practical demonstration on how to wipe over a cast or bandage during Wudu.'
                    },
                    {
                        'title': '21 - How to Make Wudu: wiping over plasters (bandaids) during wudhu',
                        'type': 'video',
                        'url': 'https://youtu.be/Y9t-9cVbQww',
                        'duration': timedelta(minutes=2, seconds=5),
                        'position_index': 21,
                        'brief_description': 'Rulings and practical demonstration on how to wipe over plasters or bandaids during Wudu.'
                    },
                ]
            },
            {
                'title': "The Prophet's Prayer (Salah)",
                'description': "Learn how to perform the daily prayers (Salah) exactly as the Prophet Muhammad (PBUH) taught.",
                'elements': [
                    {
                        'title': "How do we know how to pray? - The Prophet's Prayer (Part 1)",
                        'type': 'video',
                        'url': 'https://youtu.be/1GkEChRVbHY',
                        'duration': timedelta(minutes=1, seconds=23),
                        'position_index': 1,
                        'brief_description': "Introduction to the Prophet's prayer and understanding how the details of Salah have been preserved and taught."
                    },
                    {
                        'title': "Importance of Salah - The Prophet's Prayer (Part 2)",
                        'type': 'video',
                        'url': 'https://youtu.be/iWsz8G8GGlQ',
                        'duration': timedelta(minutes=1, seconds=49),
                        'position_index': 2,
                        'brief_description': "Understanding the spiritual and practical significance of performing daily prayers in Islam."
                    },
                    {
                        'title': "Wudu as condition of salah - The Prophet's Prayer (Part 3)",
                        'type': 'video',
                        'url': 'https://youtu.be/IVX-JcOCGDk',
                        'duration': timedelta(minutes=1, seconds=21),
                        'position_index': 3,
                        'brief_description': "Exploring why ritual purification (Wudu) is an essential prerequisite for the validity of prayer."
                    },
                    {
                        'title': "Conditions of Salah - The Prophet's Prayer (Part 4)",
                        'type': 'video',
                        'url': 'https://youtu.be/IaM8yTDMYKg',
                        'duration': timedelta(minutes=2, seconds=36),
                        'position_index': 4,
                        'brief_description': "Deep dive into the external conditions and requirements that must be met before starting Salah."
                    },
                    {
                        'title': "How to start the prayer(salah)? - The Prophet's Prayer (Part 5)",
                        'type': 'video',
                        'url': 'https://youtu.be/snROOID1zio',
                        'duration': timedelta(minutes=3, seconds=20),
                        'position_index': 5,
                        'brief_description': "Step-by-step guidance on how to make the intention, stand facing the Qiblah, and make the opening Takbeer."
                    },
                    {
                        'title': "Where to place the hands? - The Prophet's Prayer (Part 6)",
                        'type': 'video',
                        'url': 'https://youtu.be/rHJDUUtfhpM',
                        'duration': timedelta(minutes=6, seconds=20),
                        'position_index': 6,
                        'brief_description': "Detailed explanation of the correct positioning of the hands on the chest while standing in prayer."
                    },
                    {
                        'title': "Dua al-istiftaah, Al-Fatiha - The Prophet's Prayer (Part 7)",
                        'type': 'video',
                        'url': 'https://youtu.be/6X4MYkIlm80',
                        'duration': timedelta(minutes=4, seconds=17),
                        'position_index': 7,
                        'brief_description': "Learning the opening supplication (Dua al-Istiftaah) and the correct recitation of Surah Al-Fatiha."
                    },
                    {
                        'title': "Surah after Al-Fatiha is Wajib? - The Prophet's Prayer (Part 8)",
                        'type': 'video',
                        'url': 'https://youtu.be/BGNf6mybWuo',
                        'duration': timedelta(minutes=2, seconds=10),
                        'position_index': 8,
                        'brief_description': "Rulings regarding reciting additional Surahs after Al-Fatiha in different units (Rak'ahs) of Salah."
                    },
                    {
                        'title': "How should I perform ruku? - The Prophet's Prayer (Part 9)",
                        'type': 'video',
                        'url': 'https://youtu.be/b4TQ_dD4qQw',
                        'duration': timedelta(minutes=9, seconds=2),
                        'position_index': 9,
                        'brief_description': "Demonstrating the correct posture, movements, and supplications during bowing (Ruku)."
                    },
                    {
                        'title': "How do I perform sujood? - The Prophet's Prayer (Part 10)",
                        'type': 'video',
                        'url': 'https://youtu.be/8GMkD75i7SE',
                        'duration': timedelta(minutes=11, seconds=1),
                        'position_index': 10,
                        'brief_description': "Comprehensive explanation of the posture, seven points of contact, and supplications in prostration (Sujood)."
                    },
                    {
                        'title': "How to stand in prayer (salah)? - The Prophet's Prayer (Part 11)",
                        'type': 'video',
                        'url': 'https://youtu.be/_JuoszCiK-k',
                        'duration': timedelta(minutes=1, seconds=19),
                        'position_index': 11,
                        'brief_description': "Rulings on standing during prayer and proper alignment of the feet."
                    },
                    {
                        'title': "Can I keep my eyes closed during prayer? - The Prophet's Prayer (Part 12)",
                        'type': 'video',
                        'url': 'https://youtu.be/YIWO9wAgdYA',
                        'duration': timedelta(minutes=4, seconds=31),
                        'position_index': 12,
                        'brief_description': "Understanding where to look during prayer and the ruling on closing one's eyes during Salah."
                    },
                    {
                        'title': "How to perform tashahud in prayer? - Prophet's Prayer (Part 13)",
                        'type': 'video',
                        'url': 'https://youtu.be/BRmlsdSNwPQ',
                        'duration': timedelta(minutes=9, seconds=54),
                        'position_index': 13,
                        'brief_description': "Step-by-step guide on how to sit, point the finger, and recite the Tashahhud and prayers upon the Prophet."
                    },
                ]
            },
            {
                'title': 'Ramadan & Fasting (Sawm)',
                'description': 'Understand the spiritual, health, and legal aspects of fasting during the holy month of Ramadan.',
                'elements': [
                    {
                        'title': 'How To Fast Ramadan Correctly | Abu Bakr Zoud',
                        'type': 'video',
                        'url': 'https://youtu.be/w7cZKLTwlTs?si=kffr3xkOjDvNpCVY',
                        'duration': timedelta(minutes=38, seconds=49),
                        'position_index': 1,
                        'brief_description': 'A comprehensive guide by Abu Bakr Zoud on how to observe fasting during the holy month of Ramadan correctly in accordance with Islamic teachings.'
                    },
                    {
                        'title': 'Why We Fast in Ramadan & How to Make it Meaningful',
                        'type': 'video',
                        'url': 'https://youtu.be/ehoScgat2dQ?si=rSKNWMGxO8yzoLP9',
                        'duration': timedelta(minutes=45, seconds=48),
                        'position_index': 2,
                        'brief_description': 'An inspiring and educational lecture by Mufti Menk exploring the spiritual purposes of fasting and how to make the most out of Ramadan.'
                    },
                ]
            },
            {
                'title': 'Charity & Almsgiving (Zakat)',
                'description': 'Explore the third pillar of Islam, its role in social welfare, and how to calculate Zakat.',
                'elements': [
                    {
                        'title': 'A brief explanation about Zakat - Assim al hakeem',
                        'type': 'video',
                        'url': 'https://youtu.be/_3dmRrk7hqg?si=jJCT6PXxB4lPbeZL',
                        'duration': timedelta(minutes=12, seconds=33),
                        'position_index': 1,
                        'brief_description': 'A clear and concise explanation of the rules and core concept of Zakat by Sheikh Assim al-Hakeem.'
                    },
                    {
                        'title': 'How to Calculate Zakat the Right Way | Ramadan Reflections | Sh. Mohammad Elshinawy',
                        'type': 'video',
                        'url': 'https://www.youtube.com/live/O3jRAHt7VZ8?si=qe-wq0MRbC01B9t3',
                        'duration': timedelta(hours=1, minutes=1, seconds=35),
                        'position_index': 2,
                        'brief_description': 'A detailed guide on calculating your Zakat accurately, covering Nisab, cash, gold, and common scenarios with Sheikh Mohammad Elshinawy.'
                    },
                ]
            },
            {
                'title': 'Pilgrimage (Hajj & Umrah)',
                'description': 'The journey of a lifetime: learn the history, rites, and spiritual depth of Hajj and Umrah.',
                'elements': [
                    {
                        'title': 'The Most Important Day of Your Life | Mufti Menk & Dr. Omar Suleiman',
                        'type': 'video',
                        'url': 'https://youtu.be/GuUMcijelm8',
                        'duration': timedelta(minutes=17, seconds=17),
                        'position_index': 1,
                        'brief_description': 'Understanding the spiritual weight and importance of the day of Arafah.'
                    },
                    {
                        'title': 'The Best Dua On Arafah | Dr. Omar Suleiman',
                        'type': 'video',
                        'url': 'https://youtu.be/VmK-LX-MZIU',
                        'duration': timedelta(seconds=38),
                        'position_index': 2,
                        'brief_description': 'Learning the best supplication (Dua) to make on the day of Arafah.'
                    },
                    {
                        'title': 'Umrah and Hajj 101 | Renew Your Intentions & Ask For Forgiveness | Part 1 | Dr. Omar Suleiman',
                        'type': 'video',
                        'url': 'https://youtu.be/S8U4GyPK4SY',
                        'duration': timedelta(minutes=5, seconds=24),
                        'position_index': 3,
                        'brief_description': 'Preparing your heart, renewing intentions, and seeking forgiveness before embarking on the journey.'
                    },
                    {
                        'title': 'Umrah and Hajj 101 | What To Bring & Preparing Your Will | Part 2 | Dr. Omar Suleiman',
                        'type': 'video',
                        'url': 'https://youtu.be/q9fKw81oTp8',
                        'duration': timedelta(minutes=12, seconds=47),
                        'position_index': 4,
                        'brief_description': 'Practical preparation: checklist of what to pack and understanding the spiritual requirement of writing a will.'
                    },
                    {
                        'title': 'Umrah and Hajj 101 | A Test of Your Patience | Part 3 | Dr. Omar Suleiman',
                        'type': 'video',
                        'url': 'https://youtu.be/7kq9tZ0Sdtc',
                        'duration': timedelta(minutes=2, seconds=51),
                        'position_index': 5,
                        'brief_description': 'Mental and spiritual preparation for the physical trials and necessity of extreme patience during Hajj.'
                    },
                    {
                        'title': 'Umrah and Hajj 101 | The Fiqh & Vocabulary | Part 4 | Dr. Omar Suleiman',
                        'type': 'video',
                        'url': 'https://youtu.be/TcFKEEwE_b8',
                        'duration': timedelta(minutes=9, seconds=27),
                        'position_index': 6,
                        'brief_description': 'Understanding key Islamic legal (Fiqh) terms and essential vocabulary related to Hajj and Umrah.'
                    },
                    {
                        'title': 'Umrah and Hajj 101 | How to Start | Part 5 | Dr. Omar Suleiman',
                        'type': 'video',
                        'url': 'https://youtu.be/0ZQHvQK4E7Y',
                        'duration': timedelta(minutes=8, seconds=6),
                        'position_index': 7,
                        'brief_description': 'Step-by-step instructions on entering the state of consecration (Ihram) and beginning your journey.'
                    },
                    {
                        'title': "Umrah and Hajj 101 | The Do's and Don'ts | Part 6 | Dr. Omar Suleiman",
                        'type': 'video',
                        'url': 'https://youtu.be/Bddm7fTNjGE',
                        'duration': timedelta(minutes=13, seconds=37),
                        'position_index': 8,
                        'brief_description': 'Understanding the prohibitions (restrictions) and guidelines in the state of Ihram.'
                    },
                    {
                        'title': 'Umrah and Hajj 101 | How To Perform Tawaf (Circumambulation) | Part 7 | Dr. Omar Suleiman',
                        'type': 'video',
                        'url': 'https://youtu.be/7DezT6AEnmA',
                        'duration': timedelta(minutes=12, seconds=1),
                        'position_index': 9,
                        'brief_description': 'Step-by-step video guide on performing the Tawaf (circumambulation) around the Kaaba.'
                    },
                    {
                        'title': 'Umrah and Hajj 101 | Finishing Your Umrah & Starting Your Hajj | Part 8 | Dr. Omar Suleiman',
                        'type': 'video',
                        'url': 'https://youtu.be/SkGfdaISom4',
                        'duration': timedelta(minutes=10, seconds=50),
                        'position_index': 10,
                        'brief_description': 'Transitioning from the minor pilgrimage (Umrah) to the major pilgrimage (Hajj).'
                    },
                    {
                        'title': "Umrah and Hajj 101 | Arafah: A Day of Du'a | Part 9 | Dr. Omar Suleiman",
                        'type': 'video',
                        'url': 'https://youtu.be/kOGzTd2v78U',
                        'duration': timedelta(minutes=10, seconds=12),
                        'position_index': 11,
                        'brief_description': 'The core of Hajj: standing on Arafah, making sincere supplications, and connecting with Allah.'
                    },
                    {
                        'title': 'Umrah and Hajj 101 | Eid Day Through the 12th of Dhul Hijjah | Part 10 | Dr. Omar Suleiman',
                        'type': 'video',
                        'url': 'https://youtu.be/onriPh18GR8',
                        'duration': timedelta(minutes=11, seconds=18),
                        'position_index': 12,
                        'brief_description': 'Detailed breakdown of the Hajj rites on Eid Day and the Days of Tashreeq.'
                    },
                    {
                        'title': 'Umrah and Hajj 101 | Farewell Tawaf & Women on Their Cycle | Part 11/11 | Dr. Omar Suleiman',
                        'type': 'video',
                        'url': 'https://youtu.be/_0APbUNmdSM',
                        'duration': timedelta(minutes=8, seconds=11),
                        'position_index': 13,
                        'brief_description': 'Understanding the Farewell Tawaf (Tawaf al-Wada) and specific rulings for women.'
                    },
                ]
            },
            {
                'title': 'الوضوء',
                'description': 'تعلم صفة الوضوء الصحيحة كما توضأ النبي صلى الله عليه وسلم والأحكام المتعلقة بالطهارة.',
                'elements': [
                    {
                        'title': 'عمليا.. كيف كان يتوضأ الرسول ﷺ',
                        'type': 'video',
                        'url': 'https://youtu.be/HMERx-0_Koo?si=uNZQnMtvJ7THllHM',
                        'duration': timedelta(minutes=11, seconds=28),
                        'position_index': 1,
                        'brief_description': 'شرح عملي مفصل لصفة الوضوء النبوية يقدمه فضيلة الشيخ الدكتور عمر عبد الكافي، مبيناً السنن والمستحبات والأخطاء الشائعة.'
                    },
                ]
            },
            {
                'title': 'الصلاة',
                'description': 'تعلم كيفية الصلاة الصحيحة خطوة بخطوة بالصفة الواردة عن النبي صلى الله عليه وسلم.',
                'elements': [
                    {
                        'title': 'عمليا.. تعلم كيفية الصلاة الصحيحة',
                        'type': 'video',
                        'url': 'https://youtu.be/QIi6YSJfPTw?si=BQZiw5L5Z-OaGn6e',
                        'duration': timedelta(minutes=15, seconds=15),
                        'position_index': 1,
                        'brief_description': 'شرح عملي وتوضيحي شامل لكيفية أداء الصلاة بالطريقة الصحيحة وفقاً للسنة النبوية الشريفة.'
                    },
                ]
            },
            {
                'title': 'العمرة',
                'description': 'تعلم كيفية أداء مناسك العمرة خطوة بخطوة من النية والإحرام إلى إتمام جميع الشعائر.',
                'elements': [
                    {
                        'title': 'فيلم تعليمي صفة العمرة من النية إلى تمامها',
                        'type': 'video',
                        'url': 'https://youtu.be/IUjFKJGa9Jw?si=kQIr_CPyyP1i_QbN',
                        'duration': timedelta(minutes=12, seconds=19),
                        'position_index': 1,
                        'brief_description': 'عرض مرئي تعليمي مفصل وواضح يشرح كيفية أداء مناسك العمرة بالطريقة الصحيحة خطوة بخطوة.'
                    },
                ]
            },
            {
                'title': 'الزكاة',
                'description': 'تعلم أحكام الزكاة وشروطها وكيفية حساب زكاة المال وزكاة الفطر ومصارفها الشرعية.',
                'elements': [
                    {
                        'title': 'بطريقة مبسطة شرح زكاة المال وإجابة أهم الأسئلة',
                        'type': 'video',
                        'url': 'https://youtu.be/NyPugm_OXSQ?si=jMTw63cnUsZ4M61R',
                        'duration': timedelta(minutes=10, seconds=41),
                        'position_index': 1,
                        'brief_description': 'شرح مبسط وميسر لأحكام زكاة المال ونصابها وكيفية حسابها مع الإجابة على الأسئلة الشائعة يقدمه أمير منير.'
                    },
                    {
                        'title': 'ما هي زكاة الفطر وما حكمها؟ ',
                        'type': 'video',
                        'url': 'https://youtu.be/ZFsh6aqP0aM?si=9vgDFs6KIHEkBK4z',
                        'duration': timedelta(minutes=1, seconds=7),
                        'position_index': 2,
                        'brief_description': 'فتوى موجزة للشيخ عثمان الخميس يوضح فيها مفهوم زكاة الفطر وحكمها الشرعي ومصارفها.'
                    },
                    {
                        'title': 'أفضل وقت لإخراج زكاة الفطر ',
                        'type': 'video',
                        'url': 'https://youtu.be/gG_da8MuyUA?si=xzpG9AlZkBsKxEoN',
                        'duration': timedelta(seconds=35),
                        'position_index': 3,
                        'brief_description': 'فتوى قصيرة ومباشرة لفضيلة الشيخ عثمان الخميس يوضح فيها أفضل الأوقات والسنن المستحبة لإخراج زكاة الفطر.'
                    },
                ]
            },
            {
                'title': 'الصيام',
                'description': 'تعلم فقه الصيام وأحكامه الأساسية من خلال دورة فقه الصيام للشيخ الدكتور عثمان الخميس.',
                'elements': [
                    {
                        'title': 'تعريف الصيام',
                        'type': 'video',
                        'url': 'https://youtu.be/np5WcOryoQM?si=0LQ7UgPfRgKFZkJ3',
                        'duration': timedelta(minutes=1, seconds=13),
                        'position_index': 1,
                        'brief_description': 'تعريف الصيام لغة وشرعاً وبيان حقيقته في الشريعة الإسلامية.'
                    },
                    {
                        'title': 'وجوب صيام رمضان',
                        'type': 'video',
                        'url': 'https://youtu.be/i9PJoY4YS5o?si=x6JuoRBlVveoyoHd',
                        'duration': timedelta(seconds=31),
                        'position_index': 2,
                        'brief_description': 'بيان حكم صيام شهر رمضان المبارك والأدلة على وجوبه وفرضيته على كل مسلم مكلف.'
                    },
                    {
                        'title': 'النية في الصيام',
                        'type': 'video',
                        'url': 'https://youtu.be/gGoC8HzxXdc?si=OnN4Z-Hbf0NuEp9K',
                        'duration': timedelta(minutes=3, seconds=25),
                        'position_index': 3,
                        'brief_description': 'شرح حكم النية في الصيام ووقتها، وهل تكفي نية واحدة للشهر كله أم يجب تجديدها كل ليلة.'
                    },
                ]
            },
        ]
        
        # Clean up old courses that are no longer in the seed data
        seen_courses = [course_data['title'] for course_data in courses_data]
        deleted_courses_count, _ = Course.objects.exclude(title__in=seen_courses).delete()
        if deleted_courses_count > 0:
            self.stdout.write(self.style.WARNING(f'  Cleaned up {deleted_courses_count} obsolete courses.'))
        
        from django.utils.text import slugify

        def get_safe_slug(title):
            custom_slugs = {
                'الوضوء': 'wudu-arabic',
                'الصلاة': 'salah-arabic',
                'العمرة': 'umrah-arabic',
                'الزكاة': 'zakat-arabic',
                'الصيام': 'fasting-arabic',
            }
            if title in custom_slugs:
                return custom_slugs[title]
            return slugify(title)

        base_time = timezone.now()

        for idx, course_data in enumerate(courses_data):
            slug_val = get_safe_slug(course_data['title'])
            
            course, created = Course.objects.get_or_create(
                title=course_data['title'],
                defaults={
                    'description': course_data['description'],
                    'slug': slug_val,
                }
            )
            
            if not created:
                course.description = course_data['description']
                course.slug = slug_val
                course.save()
                self.stdout.write(f'  Updated course: {course.title}')
            else:
                self.stdout.write(f'  Created course: {course.title}')

            # Explicitly update created_at to bypass auto_now_add and preserve exact list ordering
            Course.objects.filter(id=course.id).update(created_at=base_time - timedelta(seconds=idx))
            
            # Create or update course elements
            seen_elements = []
            for element_data in course_data['elements']:
                element, elem_created = CourseElement.objects.update_or_create(
                    course=course,
                    position_index=element_data['position_index'],
                    defaults={
                        'title': element_data['title'],
                        'type': element_data['type'],
                        'url': element_data['url'],
                        'duration': element_data['duration'],
                        'brief_description': element_data['brief_description'],
                    }
                )
                seen_elements.append(element.id)
                if elem_created:
                    self.stdout.write(f'    Added element: {element.title}')
                else:
                    self.stdout.write(f'    Updated element: {element.title}')
            
            # Clean up old elements for this course that are no longer in the seed data
            deleted_count, _ = CourseElement.objects.filter(course=course).exclude(id__in=seen_elements).delete()
            if deleted_count > 0:
                self.stdout.write(f'    Cleaned up {deleted_count} obsolete elements for {course.title}')