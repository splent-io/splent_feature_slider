from splent_io.splent_feature_slider.models import Slide
from splent_io.splent_feature_slider.repositories import SliderRepository
from splent_framework.db import db
from splent_framework.services.BaseService import BaseService


class SliderService(BaseService):
    """Homepage carousel slides, each backed by a media-library image."""

    def __init__(self):
        super().__init__(SliderRepository())

    def active_slides(self):
        """Active slides that still have an image, in display order."""
        return [s for s in self.repository.active() if s.media is not None]

    def all_slides(self):
        return self.repository.in_order()

    def get(self, slide_id):
        return self.repository.get_by_id(slide_id)

    def create(self, **data):
        slide = Slide(**data)
        db.session.add(slide)
        db.session.commit()
        return slide

    def update(self, slide, **data):
        for key, value in data.items():
            setattr(slide, key, value)
        db.session.commit()
        return slide

    def delete(self, slide):
        db.session.delete(slide)
        db.session.commit()
