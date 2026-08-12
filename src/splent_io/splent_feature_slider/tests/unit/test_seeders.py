"""
Unit tests for the slider seeder.

MediaService and the DB insert are mocked: the seeder only has to bundle the
seed images, register them in the media library and build the two hero slides
with the old-site copy.
"""

import os
from unittest.mock import MagicMock, patch

from splent_io.splent_feature_slider.seeders import SplentFeatureSliderSeeder

SEED_MEDIA_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "seed_media",
)


def _run_seeder():
    """Run the seeder with MediaService and seed() mocked; return the slides."""
    media_service = MagicMock()
    media_service.import_from_file.return_value = MagicMock(id=42)
    seeder = SplentFeatureSliderSeeder()
    with (
        patch(
            "splent_io.splent_feature_slider.seeders.MediaService",
            return_value=media_service,
        ),
        patch.object(seeder, "seed") as seed_mock,
    ):
        seeder.run()
    return seed_mock.call_args[0][0], media_service


def test_seed_images_are_bundled():
    for filename in ("lab-group-photo.jpeg", "etsii-building.jpg"):
        assert os.path.isfile(os.path.join(SEED_MEDIA_DIR, filename))


def test_seeds_two_active_slides_in_order():
    slides, _ = _run_seeder()
    assert len(slides) == 2
    assert [s.order for s in slides] == [1, 2]
    assert all(s.active for s in slides)
    assert all(s.media_id == 42 for s in slides)


def test_slides_carry_the_old_site_copy():
    slides, _ = _run_seeder()
    for slide in slides:
        assert slide.title == "Our goal"
        assert slide.caption == "Developing technology to transform Andalucía"
        assert slide.link == "/about"


def test_images_are_imported_with_idempotent_source_keys():
    _, media_service = _run_seeder()
    keys = [
        call.kwargs["source_key"]
        for call in media_service.import_from_file.call_args_list
    ]
    assert keys == [
        "seed://slider/lab-group-photo.jpeg",
        "seed://slider/etsii-building.jpg",
    ]
    for call in media_service.import_from_file.call_args_list:
        assert os.path.isfile(call.args[0])
