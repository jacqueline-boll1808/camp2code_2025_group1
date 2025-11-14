import dash
import plotly.graph_objs as go
import pandas as pd
import plotly.express as px
import time

from dash import dcc, html
from dash.dependencies import Input, Output

# Dash App erstellen
app = dash.Dash(__name__)

path = input("Please enter path to csv: ")
df = pd.read_csv(path)

app.layout = html.Div([
    html.H1("Daten von Hauptprogramm"),
    
    dcc.Graph(id='graph'),
    
    # # Interval für Updates
    # dcc.Interval(
    #     id='interval-component',
    #     interval=1000,  # 1 Sekunde
    #     n_intervals=0
    # ),
    dcc.Dropdown(df.columns.values, 'speed', id='dropdown-selection'), 
    #dcc.Graph(id='graph-content')
])


@app.callback(
    Output('graph', 'figure'),
    Input('dropdown-selection', 'value')
)
def update_graph(value):
    #fig = go.Figure()
    #fig.add_trace(go.Scatter(x=x_data, y=y_data, mode='lines+markers'))
    #return fig
    return px.line(df, x='timestamp', y=value)

# Funktion zum Starten der App
if __name__ == '__main__':
    app.run(debug=True)#, use_reloader=False)  # reloader=False, wenn Threading verwendet wird


