import os
import zipfile
import configparser
import shutil
from PIL import Image
from moviepy import ImageSequenceClip

@lambda _: _("animation.conf")
def create_bootanimation(conf_file):
    # Read the configuration file
    config = configparser.ConfigParser()
    config.read(conf_file)

    # Extract configuration values
    output_filename = config.get('animation', 'output_filename', fallback='bootanimation.zip')
    width = config.getint('animation', 'width')
    height = config.getint('animation', 'height')
    fps = config.getint('animation', 'fps')
    generate_preview = config.getboolean('animation', 'generate_preview', fallback=False)

    # Handle parts
    part = config.getint('animation', 'part', fallback=None)
    loop_count = config.getint('animation', 'loop_count', fallback=0)
    pause_on = config.getint('animation', 'pause_on', fallback=0)
    folder = config.get('animation', 'folder', fallback='./frames')

    # Print the options read from the config
    print(f"Options read from {conf_file}:")
    print(f"\toutput_filename = {output_filename}")
    print(f"\twidth = {width}")
    print(f"\theight = {height}")
    print(f"\tfps = {fps}")
    print(f"\tgenerate_preview = {generate_preview}")
    print(f"\tpart = {part}")
    print(f"\tloop_count = {f"{loop_count} (part will repeat infinitely)" if loop_count == 0 else loop_count}")
    print(f"\tpause_on = {f"{pause_on} (part will never pause)" if pause_on == 0 else pause_on}")
    print(f"\tfolder = {folder} ({os.path.abspath(folder)})")

    # Create a temporary directory to build the bootanimation
    temp_dir = os.path.join(os.getcwd(), "bootanimation_temp")
    os.makedirs(temp_dir, exist_ok=True)

    # Create desc.txt
    desc_content = f"{width} {height} {fps}\n"
    if part is not None:
        part_name = f"part{part}"
    else:
        part_name = "part0"

    desc_content += f"p {loop_count} {pause_on} {part_name}\n"
    part_dir = os.path.join(temp_dir, part_name)
    os.makedirs(part_dir, exist_ok=True)

    with open(os.path.join(temp_dir, "desc.txt"), "w") as desc_file:
        desc_file.write(desc_content)

    # Copy frames to the part folder (instead of moving them)
    frames_dir = os.path.abspath(folder)  # Ensure absolute path for consistency
    if os.path.exists(frames_dir):
        for frame in sorted(os.listdir(frames_dir)):
            frame_path = os.path.join(frames_dir, frame)
            if os.path.isfile(frame_path):
                shutil.copy(frame_path, os.path.join(part_dir, frame))
    else:
        raise FileNotFoundError(f"The frames folder '{frames_dir}' does not exist.")

    # Create bootanimation.zip with maximum compression
    output_zip_path = os.path.abspath(output_filename)
    with zipfile.ZipFile(output_zip_path, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zipf:
        for root, dirs, files in os.walk(temp_dir):
            for frame_n, file in enumerate(files):
                print("\033[K\033[F\r")  # Clear the line
                print(f"Processing {output_filename}. {round((frame_n/len(files))*100)}%", end="")
                file_path = os.path.join(root, file)
                arcname = os.path.relpath(file_path, temp_dir)
                zipf.write(file_path, arcname)
    print("")

    # Generate MP4 preview if requested
    if generate_preview:
        print("Generating MP4 preview...")
        frame_files = sorted([os.path.join(part_dir, f) for f in os.listdir(part_dir) if f.endswith('.png')])
        clip = ImageSequenceClip(frame_files, fps=fps)
        preview_filename = os.path.splitext(output_zip_path)[0] + f"_preview-{fps}fps.mp4"
        clip.write_videofile(preview_filename, fps=fps)
        print(f"Preview created successfully: {preview_filename}")

    # Clean up the temporary directory
    for root, dirs, files in os.walk(temp_dir, topdown=False):
        for name in files:
            os.remove(os.path.join(root, name))
        for name in dirs:
            os.rmdir(os.path.join(root, name))
    os.rmdir(temp_dir)

    print(f"Bootanimation created successfully: {output_zip_path}")