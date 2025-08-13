from hexagon.adapters.inbound.flask_adapter import FlaskAdapter
from hexagon.discovery.app import App
from hexagon.discovery.registry import UseCaseRegistry


def create_flask_app():
    """Cria aplicação Flask que roteia automaticamente para use cases"""
    
    try:
        from flask import Flask, request, jsonify
    except ImportError:
        raise ImportError("Flask not installed. Install with: pip install flask")
    
    app = Flask(__name__)
    
    # Setup dependencies na inicialização
    # setup_dependencies()
    
    @app.route('/<path:path>', methods=['GET', 'POST', 'PUT', 'DELETE'])
    def universal_handler(path):
        """Handler universal que descobre use case pela URL"""
        
        try:
            # 1. Preparar dados do request Flask
            request_data = {
                'method': request.method,
                'path': f"/{path}",
                'args': request.args.to_dict(),  # Query parameters (GET)
                'form': request.form.to_dict(),  # Form data (POST)
                'json': request.get_json() if request.is_json else None,  # JSON body
                'headers': dict(request.headers),
                'files': request.files.to_dict() if request.files else {}
            }
            
            # 2. Auto-discovery: descobrir use case pela URL
            use_case_class = App._discover_use_case_by_path(path)
            
            # 3. Executar via FlaskAdapter universal
            result = FlaskAdapter.handle(request_data, None, use_case_class)
            
            # 4. Retornar response Flask
            return jsonify({
                'success': result['success'],
                'data': result.get('data'),
                'error': result.get('error')
            }), result['status_code']
            
        except ValueError as e:
            # Use case não encontrado
            return jsonify({'error': f'Route not found: {str(e)}'}), 404
        except Exception as e:
            # Erro interno
            return jsonify({'error': f'Internal server error: {str(e)}'}), 500
    
    @app.route('/health', methods=['GET'])
    def health_check():
        """Health check endpoint"""
        return jsonify({'status': 'healthy', 'framework': 'hexlambda-flask'}), 200
    
    @app.route('/use-cases', methods=['GET'])
    def list_use_cases():
        """Debug endpoint para listar use cases disponíveis"""
        all_use_cases = UseCaseRegistry.list_all()
        return jsonify({
            'use_cases': [
                {
                    'name': name,
                    'class': use_case_class.__name__,
                    'adapter_type': getattr(use_case_class, '_inbound_config', {}).get('adapter_type', 'unknown')
                }
                for name, use_case_class in all_use_cases.items()
            ]
        }), 200
    
    return app
