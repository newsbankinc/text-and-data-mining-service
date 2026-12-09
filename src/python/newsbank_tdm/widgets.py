"""Notebook token-entry widget. The token lives only in the widget, never in the notebook file."""
from __future__ import annotations

from .session import TERMS_URL


def show_connect_widget(on_token):
    """Display a password box and Connect button; call ``on_token(token)`` when clicked."""
    try:
        import ipywidgets as widgets
        from IPython.display import clear_output, display
    except ImportError as e:  # pragma: no cover - only outside notebooks
        raise RuntimeError(
            "No token found. Set the TDM_TOKEN environment variable or call connect(token=...)."
        ) from e

    token_box = widgets.Password(
        description="Token:",
        placeholder="paste access token",
        layout=widgets.Layout(width="480px"),
    )
    button = widgets.Button(description="Connect", button_style="primary")
    terms = widgets.HTML(
        value=f'By connecting you accept and acknowledge the '
        f'<a href="{TERMS_URL}" target="_blank" rel="noopener">Terms of Use</a>'
    )
    out = widgets.Output()

    def _click(_):
        with out:
            clear_output()
            if not token_box.value:
                print("Enter a token above first.")
                return
            try:
                on_token(token_box.value)
            except Exception as e:  # show the error in the widget, not a stack trace
                print(f"Could not connect: {e}")

    button.on_click(_click)
    display(widgets.VBox([widgets.HBox([token_box, button]), terms, out]))
