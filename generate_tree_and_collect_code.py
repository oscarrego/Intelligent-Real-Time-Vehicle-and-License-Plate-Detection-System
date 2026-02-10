import os

# ============================================
# FOLDERS TO SKIP COMPLETELY
# ============================================

SKIP_FOLDERS = ["train", "test"]

# ============================================
# GENERATE DIRECTORY TREE DIAGRAM
# ============================================

def generate_tree(root_path, prefix="", output_lines=None):
    if output_lines is None:
        output_lines = []

    try:
        items = sorted(os.listdir(root_path))
    except PermissionError:
        return output_lines

    entries_count = len(items)

    for index, item in enumerate(items):
        item_path = os.path.join(root_path, item)
        connector = "└── " if index == entries_count - 1 else "├── "

        # Skip unwanted dataset directories
        if os.path.isdir(item_path) and item.lower() in SKIP_FOLDERS:
            output_lines.append(prefix + connector + item + "  [SKIPPED]")
            continue

        line = prefix + connector + item
        output_lines.append(line)

        # Recurse into subdirectories
        if os.path.isdir(item_path):
            extension_prefix = "    " if index == entries_count - 1 else "│   "
            generate_tree(item_path, prefix + extension_prefix, output_lines)

    return output_lines


# ============================================
# COMBINE EVERYTHING INTO ONE SINGLE FILE
# ============================================

def export_all(root_path, final_output_file):

    with open(final_output_file, "w", encoding="utf-8") as outfile:

        # 1. Write Directory Tree
        outfile.write("="*100 + "\n")
        outfile.write("PROJECT DIRECTORY STRUCTURE\n")
        outfile.write("="*100 + "\n\n")

        tree_output = [root_path]
        tree_output += generate_tree(root_path)

        for line in tree_output:
            outfile.write(line + "\n")

        # Separator
        outfile.write("\n\n" + "="*100 + "\n")
        outfile.write("ALL PYTHON SOURCE FILES\n")
        outfile.write("="*100 + "\n\n")

        # 2. Write all .py files
        for root, dirs, files in os.walk(root_path, topdown=True):

            # Remove skipped folders from traversal
            dirs[:] = [d for d in dirs if d.lower() not in SKIP_FOLDERS]

            for file in files:
                if file.endswith(".py"):
                    file_path = os.path.join(root, file)

                    outfile.write("\n\n" + "-"*80 + "\n")
                    outfile.write(f"FILE: {file_path}\n")
                    outfile.write("-"*80 + "\n\n")

                    try:
                        with open(file_path, "r", encoding="utf-8") as infile:
                            outfile.write(infile.read())
                    except:
                        outfile.write("[ERROR READING FILE]\n")

# ============================================
# MAIN
# ============================================

if __name__ == "__main__":
    root = r"E:\Export to Git\vehicle-system"
    final_output = os.path.join(root, "PROJECT_EXPORT.txt")

    print("Generating project export...\n")
    export_all(root, final_output)

    print("DONE. File created at:")
    print(final_output)
