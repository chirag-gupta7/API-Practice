from django.urls import path

from . import views


urlpatterns = [
	path("categories/", views.CategoryListCreateView.as_view()),
	path("menu-items/", views.MenuItemListCreateView.as_view()),
	path("menu-items/<int:pk>", views.MenuItemDetailView.as_view()),
	path("cart/menu-items/", views.CartView.as_view()),
	path("cart/orders", views.CustomerOrderView.as_view()),
	path("orders/", views.OrdersListView.as_view()),
	path("orders/<int:pk>", views.OrderDetailView.as_view()),
	path("groups/manager/users", views.ManagerGroupUserView.as_view()),
	path("groups/delivery-crew/users", views.DeliveryCrewGroupUserView.as_view()),
]
