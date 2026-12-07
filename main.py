#!/usr/bin/env python3
import os
import sys

def main():
    # Determine the directory where this script resides
    script_dir = os.path.dirname(os.path.abspath(__file__))
    source_path = os.path.join(script_dir, "keyframes.jpg")
    
    # Determine output directory from environment or default to /output
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    
    # Ensure the output directory exists
    try:
        os.makedirs(output_dir, exist_ok=True)
    except Exception as e:
        sys.stderr.write(f"Error creating output directory {output_dir}: {e}\n")
        sys.exit(1)
        
    dest_path = os.path.join(output_dir, "entry.png")
    
    # Check if keyframes.jpg exists
    if not os.path.exists(source_path):
        sys.stderr.write(f"Error: keyframes.jpg not found at {source_path}\n")
        sys.exit(1)
        
    # Copy keyframes.jpg to the destination as entry.png
    try:
        with open(source_path, "rb") as f_src:
            content = f_src.read()
        with open(dest_path, "wb") as f_dst:
            f_dst.write(content)
    except Exception as e:
        sys.stderr.write(f"Error copying keyframes.jpg to {dest_path}: {e}\n")
        sys.exit(1)
        
    # Print the output path as required
    print(dest_path)

if __name__ == "__main__":
    main()
