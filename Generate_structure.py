import os

def generate_tree(root_path, prefix="", output_lines=None):
    if output_lines is None:
        output_lines = []

    items = sorted(os.listdir(root_path))
    entries_count = len(items)

    for index, item in enumerate(items):
        item_path = os.path.join(root_path, item)
        connector = "└── " if index == entries_count - 1 else "├── "

        line = prefix + connector + item
        print(line)
        output_lines.append(line)

        if os.path.isdir(item_path):
            extension_prefix = "    " if index == entries_count - 1 else "│   "
            generate_tree(item_path, prefix + extension_prefix, output_lines)

    return output_lines


if __name__ == "__main__":
    root = r"E:\Project\Code_and_Data\YOLO_Realtime"  # Your folder

    print(root)
    output = [root]
    output += generate_tree(root)

    # Save output into directory_structure.txt inside the same folder
    save_path = os.path.join(root, "directory_structure.txt")
    with open(save_path, "w", encoding="utf-8") as f:
        for line in output:
            f.write(line + "\n")

    print("\nDirectory structure saved to:", save_path)
