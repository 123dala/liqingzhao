import os

def generate_copyright_materials(output_file='software_copyright_code.txt'):
    py_files = []
    # Collect all Python files first
    for root, dirs, files in os.walk('.'):
        if '.git' in root or '__pycache__' in root or 'venv' in root:
            continue
        for file in files:
            if file.endswith('.py'):
                py_files.append(os.path.join(root, file))
    
    all_valid_lines = []
    for f_path in py_files:
        try:
            with open(f_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
                for line in lines:
                    stripped = line.strip()
                    # Keep lines that are not entirely empty
                    if stripped:
                        all_valid_lines.append(line.rstrip('\n'))
        except Exception as e:
            # Maybe some code is not utf-8, ignore or try gbk
            try:
                with open(f_path, 'r', encoding='gbk') as f:
                    lines = f.readlines()
                    for line in lines:
                        stripped = line.strip()
                        if stripped:
                            all_valid_lines.append(line.rstrip('\n'))
            except Exception:
                pass

    total_lines = len(all_valid_lines)
    print(f"Total valid lines collected: {total_lines}")

    # Standard: first 1500 lines and last 1500 lines if total exceeds 3000
    if total_lines <= 3000:
        final_lines = all_valid_lines
    else:
        # Front 1500
        front_part = all_valid_lines[:1500]
        # End 1500
        end_part = all_valid_lines[-1500:]
        final_lines = front_part + end_part
    
    # Write to final document text file
    with open(output_file, 'w', encoding='utf-8') as out_f:
        for line in final_lines:
            out_f.write(line + '\n')
            
    print(f"Successfully generated {output_file} with {len(final_lines)} lines!")

if __name__ == '__main__':
    generate_copyright_materials()
