"""
Скрипт для генерации Python-кода из protobuf.
Запуск: python generate_proto.py
"""

import subprocess
import sys
import os

PROTO_DIR = os.path.dirname(os.path.abspath(__file__))
PROTO_FILE = os.path.join(PROTO_DIR, "glossary.proto")

def generate():
    """Генерация Python-кода из .proto файла."""
    cmd = [
        sys.executable, "-m", "grpc_tools.protoc",
        f"-I{PROTO_DIR}",
        f"--python_out={PROTO_DIR}",
        f"--grpc_python_out={PROTO_DIR}",
        PROTO_FILE
    ]
    
    print(f"Running: {' '.join(cmd)}")
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    if result.returncode != 0:
        print(f"Error: {result.stderr}")
        sys.exit(1)
    
    print("Generated files:")
    print("  - glossary_pb2.py")
    print("  - glossary_pb2_grpc.py")
    
    # Исправляем импорт в сгенерированном файле (для Python 3)
    grpc_file = os.path.join(PROTO_DIR, "glossary_pb2_grpc.py")
    if os.path.exists(grpc_file):
        with open(grpc_file, 'r') as f:
            content = f.read()
        
        # Исправляем относительный импорт
        content = content.replace(
            'import glossary_pb2 as glossary__pb2',
            'from . import glossary_pb2 as glossary__pb2'
        )
        
        # Но для запуска из той же директории оставляем как есть
        # Это workaround для совместимости
        
    print("\nDone!")

if __name__ == '__main__':
    generate()
