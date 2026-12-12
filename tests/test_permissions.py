from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from django.utils import timezone

from blog.models import Comment, Post

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize('action', ['edit_post', 'delete_post'])
def test_other_user_cannot_change_post(
    user, user_client, another_user_client, post_with_published_location,
    action,
):
    post = post_with_published_location
    post.author = user
    post.save()
    url = reverse(f'blog:{action}', args=[post.pk])
    title = post.title
    response = another_user_client.post(url, {'title': 'Changed'})
    assert response.status_code == 302
    assert response.url == reverse('blog:post_detail', args=[post.pk])
    post.refresh_from_db()
    assert post.title == title
    assert user_client.get(url).status_code == 200
    assert Post.objects.filter(pk=post.pk).exists()


@pytest.mark.parametrize('action', ['edit_comment', 'delete_comment'])
def test_comment_must_belong_to_url_post(
    user, user_client, post_with_published_location, action,
):
    post = post_with_published_location
    comment = Comment.objects.create(post=post, author=user, text='Original')
    other_post = Post.objects.create(
        title='Other', text='Other', author=user,
        pub_date=timezone.now(), category=post.category,
    )
    url = reverse(f'blog:{action}', args=[other_post.pk, comment.pk])
    assert user_client.get(url).status_code == 404
    assert user_client.post(url, {'text': 'Changed'}).status_code == 404
    comment.refresh_from_db()
    assert comment.text == 'Original'


@pytest.mark.parametrize('action', ['edit_comment', 'delete_comment'])
def test_other_user_cannot_change_comment(
    user, user_client, another_user_client, post_with_published_location,
    action,
):
    comment = Comment.objects.create(
        post=post_with_published_location, author=user, text='Original',
    )
    url = reverse(f'blog:{action}', args=[comment.post_id, comment.pk])
    response = another_user_client.post(url, {'text': 'Changed'})
    assert response.status_code in (302, 403, 404)
    comment.refresh_from_db()
    assert comment.text == 'Original'
    assert user_client.get(url).status_code == 200
    assert Comment.objects.filter(pk=comment.pk).exists()


def test_post_creation_ignores_forged_author(
    user, another_user, user_client, published_category,
):
    response = user_client.post(reverse('blog:create_post'), {
        'title': 'New post', 'text': 'Text', 'pub_date': timezone.now(),
        'category': published_category.pk, 'author': another_user.pk,
    })
    assert response.status_code == 302
    assert Post.objects.get(title='New post').author == user


def test_invalid_comment_preserves_form(
    user_client, post_with_published_location,
):
    response = user_client.post(
        reverse('blog:add_comment', args=[post_with_published_location.pk]),
        {'text': '  '},
    )
    assert response.status_code == 200
    assert response.context['form'].errors
    assert not Comment.objects.exists()


@pytest.mark.parametrize('hidden', ['is_published', 'category', 'future'])
def test_cannot_comment_on_hidden_post(
    another_user_client, post_with_published_location, hidden,
):
    post = post_with_published_location
    if hidden == 'is_published':
        post.is_published = False
    elif hidden == 'category':
        post.category.is_published = False
        post.category.save()
    else:
        post.pub_date = timezone.now() + timedelta(days=1)
    post.save()
    response = another_user_client.post(
        reverse('blog:add_comment', args=[post.pk]), {'text': 'Hidden'},
    )
    assert response.status_code == 404
    assert not Comment.objects.exists()


def test_profile_form_cannot_grant_staff(user, user_client):
    response = user_client.post(reverse('blog:edit_profile'), {
        'username': user.username, 'first_name': 'Name', 'last_name': 'Surname',
        'email': 'profile@example.com', 'is_staff': True,
        'is_superuser': True,
    })
    assert response.status_code == 302
    user.refresh_from_db()
    assert not user.is_staff
    assert not user.is_superuser


def test_author_can_open_post_after_category_deletion(
    user, user_client, post_with_published_location,
):
    post = post_with_published_location
    post.category.delete()
    post.refresh_from_db()
    assert post.category is None
    assert user_client.get(
        reverse('blog:profile', args=[user.username]),
    ).status_code == 200
    assert user_client.get(
        reverse('blog:post_detail', args=[post.pk]),
    ).status_code == 200
    assert user_client.get('/category//').status_code == 404


def test_registration_and_file_password_reset(client, settings, tmp_path):
    response = client.post(reverse('registration'), {
        'username': 'new_reader', 'password1': 'Reader-756-strong',
        'password2': 'Reader-756-strong',
    })
    assert response.status_code == 302
    reader = get_user_model().objects.get(username='new_reader')
    reader.email = 'reader@example.com'
    reader.save()
    settings.EMAIL_BACKEND = 'django.core.mail.backends.filebased.EmailBackend'
    settings.EMAIL_FILE_PATH = tmp_path
    response = client.post(reverse('password_reset'), {'email': reader.email})
    assert response.status_code == 302
    messages = list(tmp_path.iterdir())
    assert len(messages) == 1
    assert '/auth/reset/' in messages[0].read_text()
    uid = urlsafe_base64_encode(force_bytes(reader.pk))
    token = default_token_generator.make_token(reader)
    response = client.get(reverse('password_reset_confirm', kwargs={
        'uidb64': uid, 'token': token,
    }), follow=True)
    assert response.status_code == 200
    assert response.context['validlink'] is True
    response = client.post(response.request['PATH_INFO'], {
        'new_password1': 'Reader-843-different',
        'new_password2': 'Reader-843-different',
    })
    assert response.status_code == 302
    reader.refresh_from_db()
    assert reader.check_password('Reader-843-different')


def test_invalid_password_reset_link(client):
    response = client.get(reverse('password_reset_confirm', kwargs={
        'uidb64': 'invalid', 'token': 'invalid',
    }))
    assert response.status_code == 200
    assert response.context['validlink'] is False
    assert response.context['form'].non_field_errors()
