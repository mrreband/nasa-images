import os

import apod
import iotd
from logger import logger
from util import get_date, get_file_contents, write_file_contents
from requests.exceptions import HTTPError


def get_readme_path():
    python_folder = os.path.join(os.path.dirname(__file__))
    root_folder = os.path.dirname(python_folder)
    readme_path = os.path.join(root_folder, "README.md")
    return readme_path


def get_readme():
    readme_path = get_readme_path()
    return get_file_contents(file_path=readme_path)


def write_readme(file_contents):
    readme_path = get_readme_path()
    write_file_contents(file_path=readme_path, file_contents=file_contents)


def _http_error_result(ex):
    """
    build an image result dict from an HTTPError exception
    """
    status_code = ex.response.status_code if ex.response is not None else None
    error = f"{status_code} - {ex.response.reason}" if ex.response is not None else str(ex)
    return {"update": False, "url": None, "error": error, "status_code": status_code}


def get_apod(img_height):
    try:
        page_data = apod.get_post()
        image_url = apod.get_image_url(page_data=page_data)
        return {
            "update": True,
            "url": f'<a href="{image_url}"><img alt="apod" src="{image_url}" height="{img_height}" /></a>\n',
            "error": None,
            "status_code": 200,
        }
    except HTTPError as ex:
        return _http_error_result(ex)


def get_iotd(img_height):
    try:
        last_post = iotd.get_feed(iotd.iotd_url, 1)[0]
        last_post_url = last_post["link"]
        image_url = iotd.get_iotd_image_url(last_post_url, height=img_height)
        return {
            "update": True,
            "url": f'<a href="{last_post_url}"><img alt="iotd" src="{image_url}" height="{img_height}" /></a>\n',
            "error": None,
            "status_code": 200,
        }
    except HTTPError as ex:
        return _http_error_result(ex)


def get_status_badge(image_data):
    """
    build a shields.io HTTP status badge for the latest image fetch
    """
    status_code = image_data.get("status_code")
    if image_data.get("error"):
        if status_code is None:
            prefix = str(image_data["error"]).split(" - ", 1)[0].strip()
            if prefix.isdigit():
                status_code = int(prefix)
        if status_code is not None:
            return f'<img alt="HTTP {status_code}" src="https://img.shields.io/badge/http-{status_code}-red" />'
        return '<img alt="HTTP error" src="https://img.shields.io/badge/http-error-red" />'

    code = 200 if status_code is None else status_code
    if code == 200:
        return '<img alt="HTTP 200" src="https://img.shields.io/badge/http-200%20OK-brightgreen" />'
    return f'<img alt="HTTP {code}" src="https://img.shields.io/badge/http-{code}-brightgreen" />'


def update_image_section(readme, image_type, image_data, today):
    """
    update README lines for a specific image type (apod or iotd)
    """
    logger.debug(f"update image section: image_type = {image_type} today = {today}")
    logger.debug(f"image_data = {image_data}")
    for idx in range(len(readme)):
        if readme[idx].startswith(f"{image_type.upper()} image: <!-- {image_type}_last_update_date -->") and image_data["update"]:
            logger.info(f"update {image_type} last updated date to {today}")
            readme[idx] = f"{image_type.upper()} image: <!-- {image_type}_last_update_date --> (last updated {today})\n"
        elif readme[idx].startswith(f"<!-- {image_type}_last_update_status -->"):
            badge = get_status_badge(image_data)
            if image_data["error"]:
                logger.info(f"update {image_type} last update status with error {image_data['error']}")
                readme[idx] = f"<!-- {image_type}_last_update_status -->{badge} <i>(attempted {today} - {image_data['error']})</i>\n"
            else:
                logger.info(f"update {image_type} last update status with no errors")
                readme[idx] = f"<!-- {image_type}_last_update_status -->{badge}\n"
        elif f'<img alt="{image_type}"' in readme[idx] and image_data["update"]:
            logger.info(f"set {image_type} image url to {image_data['url']}")
            readme[idx] = image_data["url"]


def update_readme():
    """
    update the root README.md - set urls, last updated, and any errors for the latest images
    """
    img_height = 300

    apod = get_apod(img_height)
    iotd = get_iotd(img_height)

    readme = get_readme()
    today = get_date(days_diff=0)

    update_image_section(readme, "apod", apod, today)
    update_image_section(readme, "iotd", iotd, today)

    write_readme(file_contents=readme)


if __name__ == '__main__':
    update_readme()
