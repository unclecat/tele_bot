from flask import Flask, render_template, request, redirect, url_for
import config
import database

app = Flask(__name__)
app.secret_key = config.WEB_SECRET_KEY

database.init_db()

@app.route('/')
def index():
    global_tags = database.get_all_global_tags()
    groups = database.get_all_authorized_groups()
    
    for group in groups:
        group['tags'] = database.get_group_tags(group['group_id'])
    
    user_tags = []
    for group in groups:
        group_user_tags = database.get_all_user_tags_for_group(group['group_id'])
        for ut in group_user_tags:
            ut['group_name'] = group['group_name']
            user_tags.append(ut)
    
    return render_template('index.html', 
                         global_tags=global_tags, 
                         groups=groups, 
                         user_tags=user_tags)

@app.route('/add-global-tag', methods=['POST'])
def add_global_tag():
    tag_name = request.form.get('tag_name', '').strip()
    if tag_name:
        database.add_global_tag(tag_name)
    return redirect(url_for('index'))

@app.route('/delete-global-tag', methods=['POST'])
def delete_global_tag():
    tag_id = request.form.get('tag_id', type=int)
    if tag_id:
        database.delete_global_tag(tag_id)
    return redirect(url_for('index'))

@app.route('/authorize-group', methods=['POST'])
def authorize_group():
    group_id = request.form.get('group_id', type=int)
    group_name = request.form.get('group_name', '').strip()
    is_shared = request.form.get('is_shared', type=int, default=0)
    
    if group_id and group_name:
        database.authorize_group(group_id, group_name, bool(is_shared))
    
    return redirect(url_for('index'))

@app.route('/unauthorize-group', methods=['POST'])
def unauthorize_group():
    group_id = request.form.get('group_id', type=int)
    if group_id:
        database.unauthorize_group(group_id)
    return redirect(url_for('index'))

@app.route('/add-group-tag', methods=['POST'])
def add_group_tag():
    group_id = request.form.get('group_id', type=int)
    tag_name = request.form.get('tag_name', '').strip()
    
    if group_id and tag_name:
        database.add_group_tag(group_id, tag_name)
    
    return redirect(url_for('index'))

@app.route('/delete-group-tag', methods=['POST'])
def delete_group_tag():
    tag_id = request.form.get('tag_id', type=int)
    if tag_id:
        database.delete_group_tag(tag_id)
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(host=config.WEB_HOST, port=config.WEB_PORT, debug=True)
