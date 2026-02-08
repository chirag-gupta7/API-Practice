from decimal import Decimal
from datetime import date

from django.contrib.auth.models import Group, User
from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, status
from rest_framework import serializers as drf_serializers
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Cart, Category, MenuItem, Order
from .permissions import IsAdmin, IsDeliveryCrew, IsManager, IsCustomer
from .serializers import (
	CartSerializer,
	CategorySerializer,
	MenuItemSerializer,
	OrderSerializer,
)


class StandardResultsSetPagination(PageNumberPagination):
	page_size = 10
	page_size_query_param = "page_size"
	max_page_size = 100


class CategoryListCreateView(generics.ListCreateAPIView):
	queryset = Category.objects.all()
	serializer_class = CategorySerializer

	def get_permissions(self):
		if self.request.method == "POST":
			return [permissions.IsAuthenticated(), IsAdmin()]
		return [permissions.AllowAny()]


class MenuItemListCreateView(generics.ListCreateAPIView):
	serializer_class = MenuItemSerializer
	pagination_class = StandardResultsSetPagination

	def get_queryset(self):
		queryset = MenuItem.objects.select_related("category").all()
		category_param = self.request.query_params.get("category")
		search_param = self.request.query_params.get("search")
		if category_param:
			if category_param.isdigit():
				queryset = queryset.filter(category_id=int(category_param))
			else:
				queryset = queryset.filter(category__title__iexact=category_param)
		elif search_param:
			queryset = queryset.filter(category__title__icontains=search_param)

		ordering = self.request.query_params.get("ordering")
		if ordering in ("price", "-price"):
			queryset = queryset.order_by(ordering)

		return queryset

	def get_permissions(self):
		if self.request.method == "POST":
			return [permissions.IsAuthenticated(), IsAdmin()]
		return [permissions.AllowAny()]


class MenuItemDetailView(APIView):
	def get_permissions(self):
		if self.request.method in ("PUT", "PATCH"):
			return [permissions.IsAuthenticated()]
		if self.request.method == "DELETE":
			return [permissions.IsAuthenticated(), IsAdmin()]
		return [permissions.AllowAny()]

	def get(self, request, pk):
		menu_item = get_object_or_404(MenuItem, pk=pk)
		return Response(MenuItemSerializer(menu_item).data)

	def patch(self, request, pk):
		if not (request.user.groups.filter(name="Manager").exists() or request.user.is_staff or request.user.is_superuser):
			return Response({"detail": "Not allowed."}, status=status.HTTP_403_FORBIDDEN)
		menu_item = get_object_or_404(MenuItem, pk=pk)
		serializer = MenuItemSerializer(menu_item, data=request.data, partial=True)
		serializer.is_valid(raise_exception=True)
		serializer.save()
		return Response(serializer.data)

	def put(self, request, pk):
		if not (request.user.groups.filter(name="Manager").exists() or request.user.is_staff or request.user.is_superuser):
			return Response({"detail": "Not allowed."}, status=status.HTTP_403_FORBIDDEN)
		menu_item = get_object_or_404(MenuItem, pk=pk)
		serializer = MenuItemSerializer(menu_item, data=request.data)
		serializer.is_valid(raise_exception=True)
		serializer.save()
		return Response(serializer.data)

	def delete(self, request, pk):
		menu_item = get_object_or_404(MenuItem, pk=pk)
		menu_item.delete()
		return Response(status=status.HTTP_204_NO_CONTENT)


class ManagerGroupUserView(APIView):
	permission_classes = [permissions.IsAuthenticated, IsAdmin]

	def get(self, request):
		group, _ = Group.objects.get_or_create(name="Manager")
		users = group.user_set.all().values("id", "username", "email")
		return Response(list(users))

	def post(self, request):
		username = request.data.get("username")
		user_id = request.data.get("user_id")
		if not username and not user_id:
			return Response(
				{"detail": "Provide username or user_id."},
				status=status.HTTP_400_BAD_REQUEST,
			)

		if user_id:
			user = get_object_or_404(User, id=user_id)
		else:
			user = get_object_or_404(User, username=username)

		group, _ = Group.objects.get_or_create(name="Manager")
		group.user_set.add(user)
		return Response({"detail": "User added to Manager group."})

	def delete(self, request):
		username = request.data.get("username")
		user_id = request.data.get("user_id")
		if not username and not user_id:
			return Response(
				{"detail": "Provide username or user_id."},
				status=status.HTTP_400_BAD_REQUEST,
			)

		if user_id:
			user = get_object_or_404(User, id=user_id)
		else:
			user = get_object_or_404(User, username=username)

		group = get_object_or_404(Group, name="Manager")
		group.user_set.remove(user)
		return Response({"detail": "User removed from Manager group."})


class DeliveryCrewGroupUserView(APIView):
	permission_classes = [permissions.IsAuthenticated, IsManager]

	def get(self, request):
		group, _ = Group.objects.get_or_create(name="Delivery Crew")
		users = group.user_set.all().values("id", "username", "email")
		return Response(list(users))

	def post(self, request):
		username = request.data.get("username")
		user_id = request.data.get("user_id")
		if not username and not user_id:
			return Response(
				{"detail": "Provide username or user_id."},
				status=status.HTTP_400_BAD_REQUEST,
			)

		if user_id:
			user = get_object_or_404(User, id=user_id)
		else:
			user = get_object_or_404(User, username=username)

		group, _ = Group.objects.get_or_create(name="Delivery Crew")
		group.user_set.add(user)
		return Response({"detail": "User added to DeliveryCrew group."})

	def delete(self, request):
		username = request.data.get("username")
		user_id = request.data.get("user_id")
		if not username and not user_id:
			return Response(
				{"detail": "Provide username or user_id."},
				status=status.HTTP_400_BAD_REQUEST,
			)

		if user_id:
			user = get_object_or_404(User, id=user_id)
		else:
			user = get_object_or_404(User, username=username)

		group = get_object_or_404(Group, name="Delivery Crew")
		group.user_set.remove(user)
		return Response({"detail": "User removed from DeliveryCrew group."})


class CartView(generics.ListCreateAPIView):
	serializer_class = CartSerializer
	permission_classes = [permissions.IsAuthenticated, IsCustomer]

	def get_queryset(self):
		return Cart.objects.filter(user=self.request.user).select_related("menuitem")

	def perform_create(self, serializer):
		menuitem = serializer.validated_data["menuitem"]
		quantity = serializer.validated_data.get("quantity", 1)
		unit_price = menuitem.price
		price = Decimal(unit_price) * Decimal(quantity)
		serializer.save(
			user=self.request.user,
			unit_price=unit_price,
			price=price,
		)


class OrdersListView(APIView):
	permission_classes = [permissions.IsAuthenticated]

	def get(self, request):
		user = request.user
		if user.groups.filter(name="Manager").exists():
			queryset = Order.objects.all()
		elif user.groups.filter(name="Delivery Crew").exists() or user.groups.filter(name="DeliveryCrew").exists():
			queryset = Order.objects.filter(delivery_crew=user)
		else:
			return Response(
				{"detail": "Not allowed."},
				status=status.HTTP_403_FORBIDDEN,
			)

		return Response(OrderSerializer(queryset, many=True).data)


class CustomerOrderView(APIView):
	permission_classes = [permissions.IsAuthenticated, IsCustomer]

	def get(self, request):
		queryset = Order.objects.filter(user=request.user)
		return Response(OrderSerializer(queryset, many=True).data)

	@transaction.atomic
	def post(self, request):
		cart_items = Cart.objects.filter(user=request.user).select_related("menuitem")
		if not cart_items.exists():
			return Response(
				{"detail": "Cart is empty."},
				status=status.HTTP_400_BAD_REQUEST,
			)

		order_date_raw = request.data.get("date")
		order_date = None
		if order_date_raw:
			try:
				order_date = drf_serializers.DateField().to_internal_value(order_date_raw)
			except drf_serializers.ValidationError:
				return Response(
					{"detail": "Invalid date format. Use YYYY-MM-DD."},
					status=status.HTTP_400_BAD_REQUEST,
				)

		total = sum(item.price for item in cart_items)
		order = Order.objects.create(
			user=request.user,
			total=total,
			date=order_date or date.today(),
		)
		cart_items.delete()

		return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)


class OrderDetailView(APIView):
	permission_classes = [permissions.IsAuthenticated]

	def get(self, request, pk):
		user = request.user
		if user.groups.filter(name="Manager").exists():
			order = get_object_or_404(Order, pk=pk)
		elif user.groups.filter(name="Delivery Crew").exists() or user.groups.filter(name="DeliveryCrew").exists():
			order = get_object_or_404(Order, pk=pk, delivery_crew=user)
		else:
			return Response(
				{"detail": "Not allowed."},
				status=status.HTTP_403_FORBIDDEN,
			)
		return Response(OrderSerializer(order).data)

	def patch(self, request, pk):
		user = request.user
		if user.groups.filter(name="Manager").exists():
			order = get_object_or_404(Order, pk=pk)
			user_id = request.data.get("delivery_crew")
			if not user_id:
				return Response(
					{"detail": "Provide delivery_crew user_id."},
					status=status.HTTP_400_BAD_REQUEST,
				)
			delivery_crew = get_object_or_404(User, id=user_id)
			if not (delivery_crew.groups.filter(name="Delivery Crew").exists() or delivery_crew.groups.filter(name="DeliveryCrew").exists()):
				return Response(
					{"detail": "User is not in Delivery Crew group."},
					status=status.HTTP_400_BAD_REQUEST,
				)
			order.delivery_crew = delivery_crew
			order.save(update_fields=["delivery_crew"])
			return Response(OrderSerializer(order).data)

		if user.groups.filter(name="Delivery Crew").exists() or user.groups.filter(name="DeliveryCrew").exists():
			order = get_object_or_404(Order, pk=pk, delivery_crew=user)
			status_flag = request.data.get("status")
			if status_flag is None:
				return Response(
					{"detail": "Provide status field."},
					status=status.HTTP_400_BAD_REQUEST,
				)
			try:
				status_value = drf_serializers.BooleanField().to_internal_value(status_flag)
			except drf_serializers.ValidationError:
				return Response(
					{"detail": "Invalid status value."},
					status=status.HTTP_400_BAD_REQUEST,
				)
			order.status = status_value
			order.save(update_fields=["status"])
			return Response(OrderSerializer(order).data)

		return Response(
			{"detail": "Not allowed."},
			status=status.HTTP_403_FORBIDDEN,
		)
