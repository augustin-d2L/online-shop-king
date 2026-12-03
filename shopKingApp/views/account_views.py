from django.views.generic.base import View
from django.shortcuts import get_object_or_404, redirect, render
from django.conf import settings
from django.contrib.auth import authenticate, login,logout
from django.contrib.auth.models import User
from django.conf import settings
