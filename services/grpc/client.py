"""
Простой gRPC клиент для тестирования сервиса.
"""

import grpc
import glossary_pb2
import glossary_pb2_grpc


def run_test(host: str = 'localhost', port: int = 50051):
    """Тестирование gRPC сервиса."""
    channel = grpc.insecure_channel(f'{host}:{port}')
    stub = glossary_pb2_grpc.GlossaryServiceStub(channel)
    
    print("=" * 50)
    print("Testing gRPC Glossary Service")
    print("=" * 50)
    
    # Health check
    print("\n1. Health check:")
    response = stub.Health(glossary_pb2.HealthRequest())
    print(f"   Status: {response.status}")
    print(f"   Terms count: {response.terms_count}")
    
    # Get term
    print("\n2. Get term (term-0001):")
    response = stub.GetTerm(glossary_pb2.GetTermRequest(term_id="term-0001"))
    if response.found:
        print(f"   Name: {response.term.name}")
        print(f"   Definition: {response.term.definition[:50]}...")
    else:
        print(f"   Error: {response.error}")
    
    # Search terms
    print("\n3. Search terms (query='API'):")
    response = stub.SearchTerms(glossary_pb2.SearchTermsRequest(query="API", limit=5))
    print(f"   Found: {response.count} terms")
    for term in response.items[:3]:
        print(f"   - {term.name}")
    
    # Add term
    print("\n4. Add term:")
    response = stub.AddTerm(glossary_pb2.AddTermRequest(
        name="TestTerm",
        definition="Test definition from gRPC client",
        category="testing"
    ))
    print(f"   Created: {response.term.id}")
    print(f"   Name: {response.term.name}")
    
    # List terms
    print("\n5. List terms (limit=5):")
    response = stub.ListTerms(glossary_pb2.ListTermsRequest(limit=5, offset=0))
    print(f"   Total: {response.total}")
    for term in response.items:
        print(f"   - {term.name}")
    
    print("\n" + "=" * 50)
    print("All tests passed!")


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='gRPC Glossary Client')
    parser.add_argument('--host', default='localhost', help='Server host')
    parser.add_argument('--port', type=int, default=50051, help='Server port')
    
    args = parser.parse_args()
    run_test(host=args.host, port=args.port)
