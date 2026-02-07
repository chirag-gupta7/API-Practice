from django.urls import path

from . import views


urlpatterns = [
	path("categories/", views.CategoryListCreateView.as_view()),
	path("menu-items/", views.MenuItemListCreateView.as_view()),
	path("menu-items/<int:pk>/featured/", views.MenuItemFeaturedUpdateView.as_view()),
	path("cart/menu-items/", views.CartView.as_view()),
	path("orders/", views.OrderListCreateView.as_view()),
	path("orders/<int:pk>/assign/", views.AssignOrderToDeliveryCrewView.as_view()),
	path("orders/<int:pk>/status/", views.DeliveryCrewOrderUpdateView.as_view()),
	path("groups/manager/users", views.ManagerGroupUserView.as_view()),
	path("groups/delivery-crew/users", views.DeliveryCrewGroupUserView.as_view()),
]
