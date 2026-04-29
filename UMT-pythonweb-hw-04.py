import asyncio
import argparse
import logging
from pathlib import Path
import shutil


# ---------------- Logging ----------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


# ---------------- Argument parsing ----------------
def parse_args():
    parser = argparse.ArgumentParser(
        description="Asynchronous file sorter by extension"
    )

    parser.add_argument(
        "-s", "--source",
        required=True,
        help="Path to source directory"
    )

    parser.add_argument(
        "-o", "--output",
        required=True,
        help="Path to output directory"
    )

    return parser.parse_args()


def validate_paths(source: Path, output: Path) -> None:
    """
    Validate input paths before execution.
    """
    if not source.exists():
        raise FileNotFoundError(f"Source folder does not exist: {source}")

    if not source.is_dir():
        raise NotADirectoryError(f"Source is not a directory: {source}")

    output.mkdir(parents=True, exist_ok=True)


# ---------------- File copying ----------------
async def copy_file(file_path: Path, output: Path) -> None:
    """
    Copy file into output folder based on extension.
    """

    try:
        if not file_path.is_file():
            return

        # Safe extension handling
        suffix = file_path.suffix.lower().lstrip(".")

        if not suffix:
            suffix = "no_extension"
        elif "." in file_path.name[:-1]:
            # handle cases like .tar.gz -> take last suffix only
            suffix = file_path.suffixes[-1].lower().lstrip(".")

        target_dir = output / suffix
        target_dir.mkdir(parents=True, exist_ok=True)

        target_path = target_dir / file_path.name

        # async-friendly blocking operation
        await asyncio.to_thread(shutil.copy2, file_path, target_path)

        logger.info(f"Copied: {file_path} -> {target_path}")

    except Exception as e:
        logger.error(f"Failed to copy {file_path}: {e}")


# ---------------- Recursive async reading ----------------
async def read_folder(source: Path, output: Path) -> None:
    """
    Recursively scan folder and process files asynchronously.
    """

    tasks = []

    try:
        # recursive traversal (1.5 б)
        for item in source.rglob("*"):
            if item.is_file():
                # async task creation (1.5 б)
                tasks.append(copy_file(item, output))

        # concurrent execution
        await asyncio.gather(*tasks)

    except Exception as e:
        logger.error(f"Error while reading folder {source}: {e}")


# ---------------- Main ----------------
async def main():
    args = parse_args()

    source_path = Path(args.source).resolve()
    output_path = Path(args.output).resolve()

    try:
        validate_paths(source_path, output_path)

    except Exception as e:
        logger.error(e)
        return

    logger.info(f"Starting sorting: {source_path} -> {output_path}")

    await read_folder(source_path, output_path)

    logger.info("Sorting completed successfully")


if __name__ == "__main__":
    asyncio.run(main())