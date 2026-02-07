from decimal import Decimal

from django.contrib.auth.models import Group, User
from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, status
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
		if category_param:
			if category_param.isdigit():
				queryset = queryset.filter(category_id=int(category_param))
			else:
				queryset = queryset.filter(category__title__iexact=category_param)

		ordering = self.request.query_params.get("ordering")
		if ordering in ("price", "-price"):
			queryset = queryset.order_by(ordering)

		return queryset

	def get_permissions(self):
		if self.request.method == "POST":
			return [permissions.IsAuthenticated(), IsAdmin()]
		return [permissions.AllowAny()]


class ManagerGroupUserView(APIView):
	permission_classes = [permissions.IsAuthenticated, IsAdmin]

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

		group, _ = Group.objects.get_or_create(name="DeliveryCrew")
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

		group = get_object_or_404(Group, name="DeliveryCrew")
		group.user_set.remove(user)
		return Response({"detail": "User removed from DeliveryCrew group."})


class MenuItemFeaturedUpdateView(APIView):
	permission_classes = [permissions.IsAuthenticated, IsManager]

	def patch(self, request, pk):
		menu_item = get_object_or_404(MenuItem, pk=pk)
		featured = request.data.get("featured")
		if featured is None:
			return Response(
				{"detail": "Provide featured field."},
				status=status.HTTP_400_BAD_REQUEST,
			)
		menu_item.featured = bool(featured)
		menu_item.save(update_fields=["featured"])
		return Response(MenuItemSerializer(menu_item).data)


class AssignOrderToDeliveryCrewView(APIView):
	permission_classes = [permissions.IsAuthenticated, IsManager]

	def patch(self, request, pk):
		order = get_object_or_404(Order, pk=pk)
		user_id = request.data.get("delivery_crew")
		if not user_id:
			return Response(
				{"detail": "Provide delivery_crew user_id."},
				status=status.HTTP_400_BAD_REQUEST,
			)
		delivery_crew = get_object_or_404(User, id=user_id)
		if not delivery_crew.groups.filter(name="DeliveryCrew").exists():
			return Response(
				{"detail": "User is not in DeliveryCrew group."},
				status=status.HTTP_400_BAD_REQUEST,
			)
		order.delivery_crew = delivery_crew
		order.save(update_fields=["delivery_crew"])
		return Response(OrderSerializer(order).data)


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


class OrderListCreateView(APIView):
	permission_classes = [permissions.IsAuthenticated]

	def get(self, request):
		user = request.user
		if user.groups.filter(name="Manager").exists():
			queryset = Order.objects.all()
		elif user.groups.filter(name="DeliveryCrew").exists():
			queryset = Order.objects.filter(delivery_crew=user)
		else:
			queryset = Order.objects.filter(user=user)

		return Response(OrderSerializer(queryset, many=True).data)

	@transaction.atomic
	def post(self, request):
		if not request.user.groups.filter(name="Customer").exists():
			return Response(
				{"detail": "Only customers can place orders."},
				status=status.HTTP_403_FORBIDDEN,
			)

		cart_items = Cart.objects.filter(user=request.user).select_related("menuitem")
		if not cart_items.exists():
			return Response(
				{"detail": "Cart is empty."},
				status=status.HTTP_400_BAD_REQUEST,
			)

		total = sum(item.price for item in cart_items)
		order = Order.objects.create(user=request.user, total=total)
		cart_items.delete()

		return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)


class DeliveryCrewOrderUpdateView(APIView):
	permission_classes = [permissions.IsAuthenticated, IsDeliveryCrew]

	def patch(self, request, pk):
		order = get_object_or_404(Order, pk=pk, delivery_crew=request.user)
		status_flag = request.data.get("status")
		if status_flag is None:
			return Response(
				{"detail": "Provide status field."},
				status=status.HTTP_400_BAD_REQUEST,
			)
		order.status = bool(status_flag)
		order.save(update_fields=["status"])
		return Response(OrderSerializer(order).data)
