import os

def generate_tree(start_path, prefix=""):
    items = []
    try:
        items = os.listdir(start_path)
    except PermissionError:
        return prefix + "[ACCESS DENIED]\n"

    items.sort()
    tree_str = ""


    for index, item in enumerate(items):
        path = os.path.join(start_path, item)
        connector = "└── " if index == len(items) - 1 else "├── "
        tree_str += prefix + connector + item + "\n"

        if os.path.isdir(path):
            extension = "    " if index == len(items) - 1 else "│   "
            tree_str += generate_tree(path, prefix + extension)

    return tree_str


def save_directory_tree(folder_path, output_file="directory_tree.txt"):
    print("Generating directory structure...")
    tree = folder_path + "\n" + generate_tree(folder_path)

    with open(output_file, "w", encoding="utf-8") as f:
        f.write(tree)

    print(f"Directory structure saved to {output_file}")


# ---------------------------
# RUN SCRIPT
# ---------------------------
if __name__ == "__main__":
    folder = input("Enter folder path to scan: ").strip()

    if os.path.exists(folder):
        save_directory_tree(folder)
    else:
        print("Invalid folder path!")
