from decimal import Decimal
from django.contrib.auth.models import User
from shop.models import Category, Course, Review


def create_demo_data() -> None:
    """Create demo categories, courses, users and reviews."""

    # 1. Clear old demo data
    Review.objects.all().delete()
    Course.objects.all().delete()
    Category.objects.all().delete()

    # 2. Create demo users for feedback
    demo_users: dict[str, User] = {}

    user1, _ = User.objects.update_or_create(
        username='demo_user_1',
        defaults={
            'email': 'demo1@example.com',
            'is_staff': False,
            'is_superuser': False,
        },
    )
    user1.set_password('demo1234')
    user1.save()
    demo_users['u1'] = user1

    user2, _ = User.objects.update_or_create(
        username='demo_user_2',
        defaults={
            'email': 'demo2@example.com',
            'is_staff': False,
            'is_superuser': False,
        },
    )
    user1.set_password('demo1234')
    user1.save()
    demo_users['u2'] = user2

    # 3. Create categories
    categories_data = ['Programming', 'Marketing', 'Design']
    categories: dict[str, Category] = {}
    for title in categories_data:
        categories[title] = Category.objects.create(title=title)

    # 4. Create 12 courses
    courses_data = [
        {
            'key': 'business',
            'title': "Complete Business guide",
            'price': Decimal('79.74'),
            'students_qty': 348,
            'category': 'Marketing',
        },
        {
            'key': 'csharp',
            'title': "Complete C# guide",
            'price': Decimal('49.99'),
            'students_qty': 204,
            'category': 'Programming',
        },
        {
            'key': 'marketing',
            'title': "Complete Marketing guide",
            'price': Decimal('99.99'),
            'students_qty': 59,
            'category': 'Marketing',
        },
        {
            'key': 'python',
            'title': "Complete Python guide",
            'price': Decimal('109.99'),
            'students_qty': 106,
            'category': 'Programming',
        },
        {
            'key': 'javascript',
            'title': "Complete JavaScript guide",
            'price': Decimal('59.99'),
            'students_qty': 204,
            'category': 'Programming',
        },
        {
            'key': 'java',
            'title': "Complete Java guide",
            'price': Decimal('89.99'),
            'students_qty': 82,
            'category': 'Programming',
        },
        {
            'key': 'django',
            'title': "Complete Django guide",
            'price': Decimal('89.99'),
            'students_qty': 120,
            'category': 'Programming',
        },
        {
            'key': 'ds_algo',
            'title': "Data Structures & Algorithms",
            'price': Decimal('119.01'),
            'students_qty': 95,
            'category': 'Programming',
        },
        {
            'key': 'seo',
            'title': "Complete SEO guide",
            'price': Decimal('69.56'),
            'students_qty': 140,
            'category': 'Marketing',
        },
        {
            'key': 'uiux',
            'title': "UI/UX Design for Beginners",
            'price': Decimal('79.00'),
            'students_qty': 75,
            'category': 'Design',
        },
        {
            'key': 'graphic',
            'title': "Graphic Design with Canva",
            'price': Decimal('59.99'),
            'students_qty': 64,
            'category': 'Design',
        },
        {
            'key': 'figma',
            'title': "Figma from Zero to Hero",
            'price': Decimal('54.99'),
            'students_qty': 88,
            'category': 'Design',
        },
    ]

    courses: dict[str, Course] = {}
    for data in courses_data:
        course = Course.objects.create(
            title=data['title'],
            price=data['price'],
            students_qty=data['students_qty'],
            reviews_qty=0,
            category=categories[data['category']],
        )
        courses[data['key']] = course

    # 5. Create reviews
    reviews_data = [
        # One review
        {
            'user_key': 'u1',
            'course_key': 'python',
            'rating': 5,
            'text': "Great Python course!",
        },
        {
            'user_key': 'u2',
            'course_key': 'django',
            'rating': 4,
            'text': "Very good!",
        },
        # Two reviews per course
        {
            'user_key': 'u1',
            'course_key': 'javascript',
            'rating': 5,
            'text': "Very helpful.",
        },
        {
            'user_key': 'u2',
            'course_key': 'javascript',
            'rating': 2,
            'text': "Nice content, but could use more advanced topics.",
        },
        {
            'user_key': 'u1',
            'course_key': 'seo',
            'rating': 5,
            'text': "Very detailed SEO guide.",
        },
        {
            'user_key': 'u2',
            'course_key': 'seo',
            'rating': 3,
            'text': 'Great.',
        },
        {
            'user_key': 'u1',
            'course_key': 'uiux',
            'rating': 4,
            'text': "Nice for beginners.",
        },
        {
            'user_key': 'u2',
            'course_key': 'uiux',
            'rating': 5,
            'text': "Loved the practical UI/UX examples.",
        },
    ]

    for data in reviews_data:
        Review.objects.create(
            user=demo_users[data['user_key']],
            course=courses[data['course_key']],
            text=data['text'],
            rating=data['rating'],
        )

    # 6. Update the reviews_qty counter
    for course in Course.objects.all():
        course.reviews_qty = course.review.count()
        course.save()

    print("Demo categories, courses, users and reviews created.")


create_demo_data()
