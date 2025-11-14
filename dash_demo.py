from dash import Dash, html, dcc, callback, Output, Input
import plotly.express as px
import pandas as pd

df = pd.read_csv('Mode_1.csv')

app = Dash(__name__)

# Requires Dash 2.17.0 or later
app.layout = html.Div([
    html.H1("Daten von Hauptprogramm"),
    
    dcc.Graph(id='graph'),
    dcc.Dropdown(df.columns.values, 'speed', id='dropdown-selection'), 
    dcc.Graph(id='graph-content')
])

@callback(
    Output('graph-content', 'figure'),
    Input('dropdown-selection', 'value')
)
def update_graph(value):
    dff = df[df==value]
    return px.line(df, x='timestamp', y=value)

if __name__ == '__main__':
    app.run(debug=True)
