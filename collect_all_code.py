import os

output_file = "ALL_CODE_COMBINED.txt"   # Final file

with open(output_file, "w", encoding="utf-8") as outfile:
    for root, dirs, files in os.walk(".", topdown=True):
        for file in files:
            if file.endswith(".py"):
                file_path = os.path.join(root, file)

                outfile.write("\n\n" + "="*80 + "\n")
                outfile.write(f"FILE: {file_path}\n")
                outfile.write("="*80 + "\n\n")

                with open(file_path, "r", encoding="utf-8") as infile:
                    outfile.write(infile.read())
