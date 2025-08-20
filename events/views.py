from django.contrib.auth import authenticate
from django.shortcuts import render
from rest_framework import generics, permissions, status
from rest_framework.decorators import api_view
from rest_framework.generics import ListAPIView
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from .models import User, Event, Reservation
from .serializers import RegisterUser, UserSerializer, EventSerializer, ReservationSerializer
from .permissions import IsOwnerOrAdmin, IsAdminOrReadOnly
from django.utils.timezone import now
from datetime import timedelta

# Sign Up
class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = RegisterUser
    permission_classes = [permissions.AllowAny]
    pagination_class = None

# my profil
class MeView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        serializer = UserSerializer(request.user)
        return Response(serializer.data)

    def put(self, request):
        serializer = UserSerializer(request.user, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)



# Events get post
class EventListCreateView(generics.ListCreateAPIView):
    queryset = Event.objects.all().order_by('-date')
    serializer_class = EventSerializer
    permission_classes = [IsAdminOrReadOnly & permissions.IsAuthenticated]

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class UpcomingEvents(ListAPIView):
    serializer_class = EventSerializer
    authentication_classes = []  # désactive l'authentification pour cette vue
    permission_classes = [AllowAny]
    pagination_class = None
    def get_queryset(self):
        return Event.objects.filter(date__gte=now()).order_by('-date')[:6]


# Events get put delete
class EventDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Event.objects.all()
    serializer_class = EventSerializer
    permission_classes = [IsOwnerOrAdmin]


# Reservations get post
class ReservationListCreateView(generics.ListCreateAPIView):
    serializer_class = ReservationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Reservation.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


# Reservation delete
class ReservationDetailView(generics.RetrieveAPIView):
    serializer_class = ReservationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Reservation.objects.filter(user=self.request.user)


# Admin Dashboard
class AdminDashboardView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if request.user.role != 'admin':
            return Response({'detail': 'access denied, only admin'}, status=403)

        total_users = User.objects.filter(role='user').count()
        total_admins = User.objects.filter(role='admin').count()
        total_events = Event.objects.count()
        total_reservations = Reservation.objects.count()

        today = now().date()
        this_week = today + timedelta(days=7)
        upcoming_events = Event.objects.filter(date__date_range=(today, this_week)).count()

        return Response({
            'total_users': total_users,
            'total_admins': total_admins,
            'total_events': total_events,
            'total_reservations': total_reservations,
            'upcoming_events': upcoming_events,
        })