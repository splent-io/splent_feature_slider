from splent_io.splent_feature_slider.models import Slide
from splent_framework.repositories.BaseRepository import BaseRepository


class SliderRepository(BaseRepository):
    def __init__(self):
        super().__init__(Slide)

    def active(self) -> list[Slide]:
        return (
            Slide.query.filter_by(active=True)
            .order_by(Slide.order.asc(), Slide.id.asc())
            .all()
        )

    def in_order(self) -> list[Slide]:
        return Slide.query.order_by(Slide.order.asc(), Slide.id.asc()).all()
