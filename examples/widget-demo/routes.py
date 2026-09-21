"""FastAPI routes for the unrelated Widget example."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request, status
from models import StoredWidget, Widget, WidgetCreate

router = APIRouter(prefix="/widgets", tags=["widgets"])


def get_widget_id(request: Request) -> str:
    """Retrieve a dependency initialized by the application lifespan."""

    return request.app.state.widget_id


WidgetIdDependency = Annotated[str, Depends(get_widget_id)]


@router.post(
    "",
    response_model=Widget,
    status_code=status.HTTP_201_CREATED,
)
def create_widget(widget: WidgetCreate, widget_id: WidgetIdDependency) -> Widget:
    return StoredWidget(
        widget_id=widget_id,
        warehouse_bin="A-01",
        reserved_quantity=min(2, widget.quantity),
        **widget.model_dump(),
    )
