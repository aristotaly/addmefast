from fastapi import APIRouter
from shopassist.api.v1.endpoints import auth, stores, tickets, widget, knowledge, shopify_routes

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(stores.router, prefix="/stores", tags=["stores"])
api_router.include_router(tickets.router, prefix="/tickets", tags=["tickets"])
api_router.include_router(widget.router, prefix="/widget", tags=["widget"])
api_router.include_router(knowledge.router, prefix="/knowledge", tags=["knowledge"])
api_router.include_router(shopify_routes.router, prefix="/stores", tags=["shopify"])
