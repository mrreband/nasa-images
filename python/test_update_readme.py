import os
import sys
from unittest.mock import patch

import requests
from requests.exceptions import HTTPError

sys.path.insert(0, os.path.dirname(__file__))

import update_readme


SAMPLE_README = [
    "# Nasa Images\n",
    "\n",
    "<table>\n",
    "    <tr>\n",
    '        <th style="text-align: center">\n',
    "APOD image: <!-- apod_last_update_date --> (last updated 2026-12-01)\n",
    "        </th>\n",
    '        <th style="text-align: center">\n',
    "IOTD image: <!-- iotd_last_update_date --> (last updated 2026-12-29)\n",
    "        </th>\n",
    "    </tr>\n",
    "    <tr>\n",
    '        <td style="text-align: center">\n',
    "<!-- apod_last_update_status --><i>(attempted 2026-12-29 - 503 - Service Unavailable)</i>\n",
    "        </td>\n",
    '        <td style="text-align: center">\n',
    "<!-- iotd_last_update_status -->\n",
    "        </td>\n",
    "    </tr>\n",
    "    <tr>\n",
    "        <td>\n",
    '<a href="https://example.com/old-apod.jpg"><img alt="apod" src="https://example.com/old-apod.jpg" height="300" /></a>\n',
    "        </td>\n",
    "        <td>\n",
    '<a href="https://example.com/old-iotd"><img alt="iotd" src="https://example.com/old-iotd.jpg?h=300" height="300" /></a>\n',
    "        </td>\n",
    "    </tr>\n",
    "</table>\n",
]


def test_update_image_section_adds_success_badge():
    readme = list(SAMPLE_README)
    image_data = {
        "update": True,
        "url": '<a href="https://example.com/new-iotd"><img alt="iotd" src="https://example.com/new-iotd.jpg?h=300" height="300" /></a>\n',
        "error": None,
        "status_code": 200,
    }

    update_readme.update_image_section(readme, "iotd", image_data, "2026-12-30")

    assert readme[8] == "IOTD image: <!-- iotd_last_update_date --> (last updated 2026-12-30)\n"
    assert readme[16] == (
        "<!-- iotd_last_update_status -->"
        '<img alt="HTTP 200" src="https://img.shields.io/badge/http-200%20OK-brightgreen" />\n'
    )
    assert readme[24] == image_data["url"]


def test_update_image_section_adds_error_badge_and_preserves_date():
    readme = list(SAMPLE_README)
    image_data = {
        "update": False,
        "url": None,
        "error": "504 - Gateway Timeout",
        "status_code": 504,
    }

    update_readme.update_image_section(readme, "apod", image_data, "2026-12-30")

    # Last updated date and image URL must remain unchanged on error
    assert readme[5] == "APOD image: <!-- apod_last_update_date --> (last updated 2026-12-01)\n"
    assert readme[21] == SAMPLE_README[21]
    assert readme[13] == (
        "<!-- apod_last_update_status -->"
        '<img alt="HTTP 504" src="https://img.shields.io/badge/http-504-red" /> '
        "<i>(attempted 2026-12-30 - 504 - Gateway Timeout)</i>\n"
    )


def test_update_image_section_derives_status_code_from_error_without_key():
    readme = list(SAMPLE_README)
    image_data = {
        "update": False,
        "url": None,
        "error": "503 - Service Unavailable",
    }

    update_readme.update_image_section(readme, "apod", image_data, "2026-12-30")

    assert '<img alt="HTTP 503" src="https://img.shields.io/badge/http-503-red" />' in readme[13]
    assert "<i>(attempted 2026-12-30 - 503 - Service Unavailable)</i>" in readme[13]


def test_update_image_section_success_defaults_to_200_without_status_code_key():
    readme = list(SAMPLE_README)
    image_data = {
        "update": True,
        "url": '<a href="https://example.com/new-apod.jpg"><img alt="apod" src="https://example.com/new-apod.jpg" height="300" /></a>\n',
        "error": None,
    }

    update_readme.update_image_section(readme, "apod", image_data, "2026-12-30")

    assert readme[13] == (
        "<!-- apod_last_update_status -->"
        '<img alt="HTTP 200" src="https://img.shields.io/badge/http-200%20OK-brightgreen" />\n'
    )


def test_get_apod_and_get_iotd_include_status_code():
    response = requests.Response()
    response.status_code = 504
    response.reason = "Gateway Timeout"
    http_err = HTTPError(response=response)

    with patch("update_readme.apod.get_post", side_effect=http_err):
        apod_result = update_readme.get_apod(300)
    assert apod_result == {
        "update": False,
        "url": None,
        "error": "504 - Gateway Timeout",
        "status_code": 504,
    }

    with patch("update_readme.iotd.get_feed", return_value=[{"link": "https://www.nasa.gov/image-detail/test/"}]), \
         patch("update_readme.iotd.get_iotd_image_url", return_value="https://www.nasa.gov/wp-content/uploads/test.jpg?h=300"):
        iotd_result = update_readme.get_iotd(300)
    assert iotd_result == {
        "update": True,
        "url": '<a href="https://www.nasa.gov/image-detail/test/"><img alt="iotd" src="https://www.nasa.gov/wp-content/uploads/test.jpg?h=300" height="300" /></a>\n',
        "error": None,
        "status_code": 200,
    }


def test_update_image_section_non_numeric_error_fallback():
    readme = list(SAMPLE_README)
    image_data = {
        "update": False,
        "url": None,
        "error": "Request failed",
    }

    update_readme.update_image_section(readme, "apod", image_data, "2026-12-30")

    assert readme[13] == (
        "<!-- apod_last_update_status -->"
        '<img alt="HTTP error" src="https://img.shields.io/badge/http-error-red" /> '
        "<i>(attempted 2026-12-30 - Request failed)</i>\n"
    )


def test_update_readme_end_to_end_with_repo_readme(tmp_path):
    repo_readme = update_readme.get_readme_path()
    temp_readme = tmp_path / "README.md"
    with open(repo_readme, "r", encoding="utf8") as src:
        temp_readme.write_text(src.read(), encoding="utf8")

    apod_data = {
        "update": False,
        "url": None,
        "error": "503 - Service Unavailable",
        "status_code": 503,
    }
    iotd_data = {
        "update": True,
        "url": '<a href="https://www.nasa.gov/image-detail/test/"><img alt="iotd" src="https://www.nasa.gov/wp-content/uploads/test.jpg?h=300" height="300" /></a>\n',
        "error": None,
        "status_code": 200,
    }

    with patch("update_readme.get_readme_path", return_value=str(temp_readme)), \
         patch("update_readme.get_apod", return_value=apod_data), \
         patch("update_readme.get_iotd", return_value=iotd_data), \
         patch("update_readme.get_date", return_value="2026-12-30"):
        update_readme.update_readme()

    updated = temp_readme.read_text(encoding="utf8")
    assert (
        '<!-- apod_last_update_status --><img alt="HTTP 503" src="https://img.shields.io/badge/http-503-red" /> '
        "<i>(attempted 2026-12-30 - 503 - Service Unavailable)</i>"
    ) in updated
    assert (
        '<!-- iotd_last_update_status --><img alt="HTTP 200" src="https://img.shields.io/badge/http-200%20OK-brightgreen" />'
    ) in updated
    assert "IOTD image: <!-- iotd_last_update_date --> (last updated 2026-12-30)" in updated

