import argparse
import asyncio
import logging
import shutil
from pathlib import Path


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


async def copy_file(file_path: Path, output_folder: Path) -> None:
    """Copy a file into a subfolder based on its extension."""
    try:
        extension = file_path.suffix.lower().lstrip(".") or "no_extension"
        destination_dir = output_folder / extension
        await asyncio.to_thread(destination_dir.mkdir, parents=True, exist_ok=True)

        destination_file = destination_dir / file_path.name
        await asyncio.to_thread(shutil.copy2, file_path, destination_file)
        logger.info("Copied %s -> %s", file_path, destination_file)
    except Exception as error:
        logger.error("Failed to copy file %s: %s", file_path, error)


async def read_folder(source_folder: Path, output_folder: Path) -> None:
    """Recursively read all files in a folder and process them asynchronously."""
    tasks: list[asyncio.Task] = []

    try:
        for item in await asyncio.to_thread(lambda: list(source_folder.iterdir())):
            if item.is_dir():
                tasks.append(asyncio.create_task(read_folder(item, output_folder)))
            elif item.is_file():
                tasks.append(asyncio.create_task(copy_file(item, output_folder)))
    except PermissionError as error:
        logger.error("Permission denied for folder %s: %s", source_folder, error)
    except FileNotFoundError as error:
        logger.error("Folder not found %s: %s", source_folder, error)
    except Exception as error:
        logger.error("Failed to read folder %s: %s", source_folder, error)

    if tasks:
        await asyncio.gather(*tasks, return_exceptions=True)


def parse_arguments() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description=(
            "Read all files from the source folder recursively and copy them "
            "to extension-based subfolders in the output folder."
        )
    )
    parser.add_argument(
        "source",
        help="Path to the source folder that contains files for sorting.",
    )
    parser.add_argument(
        "output",
        help="Path to the output folder where sorted files will be copied.",
    )
    return parser.parse_args()


async def main() -> None:
    """Validate arguments and start asynchronous folder processing."""
    args = parse_arguments()

    source_folder = Path(args.source)
    output_folder = Path(args.output)

    if not source_folder.exists():
        logger.error("Source folder does not exist: %s", source_folder)
        return

    if not source_folder.is_dir():
        logger.error("Source path is not a directory: %s", source_folder)
        return

    try:
        await asyncio.to_thread(output_folder.mkdir, parents=True, exist_ok=True)
    except Exception as error:
        logger.error("Failed to create output folder %s: %s", output_folder, error)
        return

    await read_folder(source_folder, output_folder)
    logger.info("Sorting completed successfully.")


if __name__ == "__main__":
    asyncio.run(main())
