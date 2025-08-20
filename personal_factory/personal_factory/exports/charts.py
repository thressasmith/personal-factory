# exports/charts.py - Interactive chart generation with Plotly
import os
import json
from pathlib import Path
import datetime as dt
from typing import Dict, Any


def make_chart(topic: str = "Sample Data", kind: str = "bar") -> str:
    """
    Generate an interactive chart using Plotly and return the HTML file path
    """
    try:
        import plotly.graph_objects as go
        from plotly.offline import plot
        
        # Create output directory
        out_dir = Path("out") / dt.date.today().isoformat()
        out_dir.mkdir(parents=True, exist_ok=True)
        
        # Generate sample data based on topic
        data = generate_sample_data(topic)
        
        # Create the interactive chart
        fig = create_plotly_chart(topic, data, kind)
        
        # Customize layout for embedding
        fig.update_layout(
            title={
                'text': f"{topic} - {kind.title()} Chart",
                'x': 0.5,
                'xanchor': 'center',
                'font': {'size': 20, 'family': 'Arial, sans-serif'}
            },
            font={'family': 'Arial, sans-serif'},
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)',
            margin={'l': 40, 'r': 40, 't': 60, 'b': 40},
            height=400,
            showlegend=True if kind.lower() == "pie" else False
        )
        
        # Generate filenames
        timestamp = dt.datetime.now().strftime("%H%M%S")
        safe_topic = "".join(c for c in topic if c.isalnum() or c in (' ', '-', '_')).rstrip()
        base_filename = f"{safe_topic[:30]}_{kind}_{timestamp}"
        
        # Save interactive HTML
        html_filepath = out_dir / f"{base_filename}.html"
        
        # Create standalone HTML
        html_content = fig.to_html(
            include_plotlyjs='cdn',
            div_id=f"chart_{timestamp}",
            config={
                'displayModeBar': True,
                'displaylogo': False,
                'modeBarButtonsToRemove': ['pan2d', 'lasso2d', 'select2d'],
                'responsive': True
            }
        )
        
        # Write HTML file
        with open(html_filepath, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        # Also save static PNG for fallback/ZIP bundles
        try:
            png_filepath = out_dir / f"{base_filename}.png"
            fig.write_image(str(png_filepath), width=800, height=500, scale=2)
        except:
            print("Note: Static PNG export failed, but interactive HTML chart created")
        
        return str(html_filepath)
        
    except ImportError:
        print("Plotly not available, falling back to matplotlib")
        return make_matplotlib_fallback_chart(topic, kind)
    except Exception as e:
        print(f"Interactive chart generation failed: {e}")
        return make_matplotlib_fallback_chart(topic, kind)


def create_plotly_chart(topic: str, data: dict, kind: str):
    """Create a Plotly chart based on type"""
    import plotly.graph_objects as go
    
    # Define color palette
    colors = ['#667eea', '#764ba2', '#f093fb', '#f5576c', '#4facfe', '#00f2fe']
    
    if kind.lower() == "line":
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=data["x"],
            y=data["y"],
            mode='lines+markers',
            line=dict(color=colors[0], width=3),
            marker=dict(size=8, color=colors[1]),
            name=topic,
            hovertemplate='<b>%{x}</b><br>Value: %{y}<extra></extra>'
        ))
        fig.update_xaxes(title_text="Time Period")
        fig.update_yaxes(title_text="Value")
        
    elif kind.lower() == "pie":
        fig = go.Figure()
        fig.add_trace(go.Pie(
            labels=data["x"],
            values=data["y"],
            hole=0.3,  # Donut style
            marker_colors=colors[:len(data["x"])],
            textinfo='label+percent',
            hovertemplate='<b>%{label}</b><br>Value: %{value}<br>Percentage: %{percent}<extra></extra>'
        ))
        
    elif kind.lower() == "scatter":
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=data["x"],
            y=data["y"],
            mode='markers',
            marker=dict(
                size=12,
                color=data["y"],
                colorscale='Viridis',
                showscale=True,
                line=dict(width=1, color='white')
            ),
            text=data["x"],
            hovertemplate='<b>%{text}</b><br>X: %{x}<br>Y: %{y}<extra></extra>'
        ))
        fig.update_xaxes(title_text="X Values")
        fig.update_yaxes(title_text="Y Values")
        
    else:  # default to bar
        fig = go.Figure()
        fig.add_trace(go.Bar(
            x=data["x"],
            y=data["y"],
            marker_color=colors[:len(data["x"])],
            text=data["y"],
            textposition='auto',
            hovertemplate='<b>%{x}</b><br>Value: %{y}<extra></extra>'
        ))
        fig.update_xaxes(title_text="Categories")
        fig.update_yaxes(title_text="Values")
    
    return fig


def make_matplotlib_fallback_chart(topic: str, kind: str) -> str:
    """Fallback to matplotlib if Plotly isn't available"""
    try:
        import matplotlib.pyplot as plt
        import matplotlib
        matplotlib.use('Agg')
        
        # Create output directory
        out_dir = Path("out") / dt.date.today().isoformat()
        out_dir.mkdir(parents=True, exist_ok=True)
        
        # Generate sample data
        data = generate_sample_data(topic)
        
        # Create the chart
        plt.figure(figsize=(10, 6))
        
        if kind.lower() == "line":
            plt.plot(data["x"], data["y"], marker='o', linewidth=2, markersize=6)
            plt.title(f"{topic} - Trend Analysis")
        elif kind.lower() == "pie":
            plt.pie(data["y"], labels=data["x"], autopct='%1.1f%%', startangle=90)
            plt.title(f"{topic} - Distribution")
        else:  # bar
            plt.bar(data["x"], data["y"], color=['#667eea', '#764ba2', '#f093fb', '#f5576c', '#4facfe'])
            plt.title(f"{topic} - Analysis")
            plt.xlabel("Categories")
            plt.ylabel("Values")
        
        plt.tight_layout()
        
        # Save the chart
        timestamp = dt.datetime.now().strftime("%H%M%S")
        safe_topic = "".join(c for c in topic if c.isalnum() or c in (' ', '-', '_')).rstrip()
        filename = f"{safe_topic[:30]}_{kind}_{timestamp}.png"
        filepath = out_dir / filename
        
        plt.savefig(filepath, dpi=300, bbox_inches='tight', facecolor='white')
        plt.close()
        
        return str(filepath)
        
    except Exception as e:
        print(f"Fallback chart generation failed: {e}")
        return None


def generate_sample_data(topic: str) -> dict:
    """Generate sample data based on the topic"""
    topic_lower = topic.lower()
    
    if "sales" in topic_lower or "revenue" in topic_lower:
        return {
            "x": ["Q1 2024", "Q2 2024", "Q3 2024", "Q4 2024"],
            "y": [120000, 135000, 148000, 162000]
        }
    elif "performance" in topic_lower:
        return {
            "x": ["Speed", "Quality", "Efficiency", "Satisfaction", "Innovation"],
            "y": [85, 92, 78, 88, 94]
        }
    elif "market" in topic_lower or "share" in topic_lower:
        return {
            "x": ["Product A", "Product B", "Product C", "Product D", "Others"],
            "y": [23, 17, 35, 15, 10]
        }
    elif "growth" in topic_lower:
        return {
            "x": ["Jan", "Feb", "Mar", "Apr", "May", "Jun"],
            "y": [100, 112, 125, 140, 158, 177]
        }
    elif "user" in topic_lower or "engagement" in topic_lower:
        return {
            "x": ["Mobile", "Desktop", "Tablet", "Smart TV", "Other"],
            "y": [45, 30, 15, 7, 3]
        }
    else:
        # Generic analytical data
        return {
            "x": ["Category A", "Category B", "Category C", "Category D", "Category E"],
            "y": [23, 45, 56, 78, 32]
        }
