from flask import Flask, render_template, jsonify
import json
import os

app = Flask(__name__)

ANIMATION_FILE = 'output/dactyl_привет я гоша.json'

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/animation')
def get_animation():
    try:
        with open(ANIMATION_FILE, 'r', encoding='utf-8') as f:
            anim = json.load(f)
        return jsonify({'success': True, 'animation': anim})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

if __name__ == '__main__':
    app.run(debug=True, port=5000)