import os

from splent_framework.seeders.BaseSeeder import BaseSeeder

from splent_io.splent_feature_media.services import MediaService
from splent_io.splent_feature_slider.models import Slide


def _seed_image(filename, title=""):
    """Import a bundled seed image into the media library and return the item.

    Idempotent: MediaService.import_from_file dedupes on source_key, so
    re-running the seeder reuses the existing MediaItem instead of duplicating
    the file.
    """
    path = os.path.join(os.path.dirname(__file__), "seed_media", filename)
    return MediaService().import_from_file(
        path, title=title, source_key="seed://slider/" + filename
    )


class SplentFeatureSliderSeeder(BaseSeeder):
    def run(self):
        # A two-image background slideshow with a single title and caption
        # overlay, the same copy on both slides. The media titles say what
        # each photo shows and name no organisation.
        slides = [
            ("lab-group-photo.jpeg", "Group photo", 1),
            ("etsii-building.jpg", "University building", 2),
        ]
        data = []
        for filename, media_title, order in slides:
            media = _seed_image(filename, title=media_title)
            data.append(
                Slide(
                    media_id=media.id,
                    title="Our goal",
                    caption="Developing technology to transform Andalucía",
                    link="/about",
                    order=order,
                    active=True,
                )
            )
        self.seed(data)
