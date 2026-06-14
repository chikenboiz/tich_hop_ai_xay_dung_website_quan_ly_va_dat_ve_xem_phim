from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from django.db.models import Avg
from django.contrib.auth.models import User
from django.core.cache import cache
from .models import Review, Movie, UserProfile

def update_movie_rating(movie):
    # Calculate average rating
    avg_rating = movie.reviews.aggregate(Avg('rating'))['rating__avg']
    # Update movie rating, default to 0.0 if no reviews
    movie.vote_average = round(avg_rating, 1) if avg_rating else 0.0
    movie.save()
    # Clear caches that display movie ratings
    cache.delete('popular_movies_v2')
    cache.delete('hot_movies_v2')
    cache.delete('now_showing_v2')

@receiver(post_save, sender=Review)
def review_post_save(sender, instance, created, **kwargs):
    # When a review is saved (created or updated)
    update_movie_rating(instance.movie)

@receiver(post_delete, sender=Review)
def review_post_delete(sender, instance, **kwargs):
    # When a review is deleted
    update_movie_rating(instance.movie)

@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.get_or_create(user=instance)

@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    if hasattr(instance, 'profile'):
        instance.profile.save()
