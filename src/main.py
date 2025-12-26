#!/usr/bin/env python3
"""Linux Port Killer - Main application entry point."""

import signal
import sys

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("AppIndicator3", "0.1")

from gi.repository import Gtk, GLib, AppIndicator3, Gdk

from .port_scanner import get_listening_ports, kill_process, filter_ports, PortInfo


class PortKillerWindow(Gtk.Window):
    """Main popup window showing listening ports."""

    def __init__(self, indicator: "PortKillerIndicator"):
        super().__init__(title="Linux Port Killer")
        self.indicator = indicator
        self.ports: list[PortInfo] = []

        self.set_default_size(400, 500)
        self.set_position(Gtk.WindowPosition.MOUSE)
        self.set_type_hint(Gdk.WindowTypeHint.POPUP_MENU)
        self.set_keep_above(True)
        self.set_decorated(True)
        self.set_resizable(True)

        # Close on focus out
        self.connect("focus-out-event", self._on_focus_out)
        self.connect("key-press-event", self._on_key_press)

        self._build_ui()

    def _build_ui(self):
        """Build the window UI."""
        # Apply custom CSS
        css_provider = Gtk.CssProvider()
        css_provider.load_from_data(self._get_css().encode())
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(),
            css_provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

        main_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.add(main_box)

        # Header
        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        header.set_margin_start(16)
        header.set_margin_end(16)
        header.set_margin_top(16)
        header.set_margin_bottom(8)
        header.get_style_context().add_class("header")

        title = Gtk.Label(label="Port Killer")
        title.get_style_context().add_class("title")
        header.pack_start(title, False, False, 0)

        self.port_count = Gtk.Label(label="0 ports")
        self.port_count.get_style_context().add_class("port-count")
        header.pack_end(self.port_count, False, False, 0)

        main_box.pack_start(header, False, False, 0)

        # Search entry
        search_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        search_box.set_margin_start(16)
        search_box.set_margin_end(16)
        search_box.set_margin_bottom(8)

        self.search_entry = Gtk.SearchEntry()
        self.search_entry.set_placeholder_text("Search by port or process name...")
        self.search_entry.connect("search-changed", self._on_search_changed)
        self.search_entry.get_style_context().add_class("search-entry")
        search_box.pack_start(self.search_entry, True, True, 0)

        main_box.pack_start(search_box, False, False, 0)

        # Scrollable port list
        scrolled = Gtk.ScrolledWindow()
        scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scrolled.set_margin_start(8)
        scrolled.set_margin_end(8)
        scrolled.set_margin_bottom(8)

        self.port_list = Gtk.ListBox()
        self.port_list.set_selection_mode(Gtk.SelectionMode.NONE)
        self.port_list.get_style_context().add_class("port-list")
        scrolled.add(self.port_list)

        main_box.pack_start(scrolled, True, True, 0)

        # Footer with refresh button
        footer = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        footer.set_margin_start(16)
        footer.set_margin_end(16)
        footer.set_margin_bottom(12)
        footer.set_margin_top(4)

        self.status_label = Gtk.Label(label="Auto-refresh: 5s")
        self.status_label.get_style_context().add_class("status")
        footer.pack_start(self.status_label, False, False, 0)

        refresh_btn = Gtk.Button(label="Refresh")
        refresh_btn.connect("clicked", lambda _: self.refresh_ports())
        refresh_btn.get_style_context().add_class("refresh-btn")
        footer.pack_end(refresh_btn, False, False, 0)

        main_box.pack_start(footer, False, False, 0)

    def _get_css(self) -> str:
        """Return CSS styles for the window."""
        return """
            window {
                background-color: #1a1a2e;
                border-radius: 12px;
            }

            .title {
                font-size: 18px;
                font-weight: bold;
                color: #ffffff;
            }

            .port-count {
                font-size: 12px;
                color: #888;
                background-color: #2d2d44;
                padding: 4px 10px;
                border-radius: 12px;
            }

            .search-entry {
                background-color: #2d2d44;
                border: none;
                border-radius: 8px;
                padding: 10px;
                color: #ffffff;
                font-size: 14px;
            }

            .search-entry:focus {
                box-shadow: 0 0 0 2px #6366f1;
            }

            .port-list {
                background-color: transparent;
            }

            .port-row {
                background-color: #2d2d44;
                border-radius: 8px;
                margin: 4px 8px;
                padding: 12px;
            }

            .port-row:hover {
                background-color: #3d3d54;
            }

            .port-number {
                font-size: 16px;
                font-weight: bold;
                color: #6366f1;
            }

            .process-name {
                font-size: 14px;
                color: #ffffff;
            }

            .process-details {
                font-size: 11px;
                color: #888;
            }

            .kill-btn {
                background-color: #ef4444;
                color: #ffffff;
                border: none;
                border-radius: 6px;
                padding: 6px 12px;
                font-weight: bold;
            }

            .kill-btn:hover {
                background-color: #dc2626;
            }

            .status {
                font-size: 11px;
                color: #666;
            }

            .refresh-btn {
                background-color: #3d3d54;
                color: #ffffff;
                border: none;
                border-radius: 6px;
                padding: 6px 16px;
            }

            .refresh-btn:hover {
                background-color: #4d4d64;
            }

            .empty-state {
                color: #666;
                font-size: 14px;
                padding: 40px;
            }
        """

    def _create_port_row(self, port_info: PortInfo) -> Gtk.ListBoxRow:
        """Create a row widget for a port."""
        row = Gtk.ListBoxRow()
        row.get_style_context().add_class("port-row")

        hbox = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        hbox.set_margin_top(4)
        hbox.set_margin_bottom(4)
        hbox.set_margin_start(4)
        hbox.set_margin_end(4)

        # Left side: port info
        info_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)

        # Port number and process name
        top_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)

        port_label = Gtk.Label(label=f":{port_info.port}")
        port_label.get_style_context().add_class("port-number")
        port_label.set_halign(Gtk.Align.START)
        top_row.pack_start(port_label, False, False, 0)

        name_label = Gtk.Label(label=port_info.process_name)
        name_label.get_style_context().add_class("process-name")
        name_label.set_halign(Gtk.Align.START)
        name_label.set_ellipsize(3)  # PANGO_ELLIPSIZE_END
        top_row.pack_start(name_label, True, True, 0)

        info_box.pack_start(top_row, False, False, 0)

        # Details
        details = Gtk.Label(label=f"PID: {port_info.pid} • {port_info.local_address}")
        details.get_style_context().add_class("process-details")
        details.set_halign(Gtk.Align.START)
        info_box.pack_start(details, False, False, 0)

        hbox.pack_start(info_box, True, True, 0)

        # Kill button
        kill_btn = Gtk.Button(label="Kill")
        kill_btn.get_style_context().add_class("kill-btn")
        kill_btn.connect("clicked", self._on_kill_clicked, port_info)
        hbox.pack_end(kill_btn, False, False, 0)

        row.add(hbox)
        return row

    def _on_kill_clicked(self, button: Gtk.Button, port_info: PortInfo):
        """Handle kill button click."""
        if kill_process(port_info.pid):
            # Refresh the list
            GLib.timeout_add(200, self.refresh_ports)
        else:
            dialog = Gtk.MessageDialog(
                transient_for=self,
                modal=True,
                message_type=Gtk.MessageType.ERROR,
                buttons=Gtk.ButtonsType.OK,
                text=f"Impossible de terminer le processus {port_info.pid}"
            )
            dialog.format_secondary_text(
                "Vous n'avez peut-etre pas les permissions necessaires. "
                "Essayez d'executer l'application avec sudo."
            )
            dialog.run()
            dialog.destroy()

    def _on_search_changed(self, entry: Gtk.SearchEntry):
        """Handle search text change."""
        self._update_list()

    def _on_focus_out(self, widget, event):
        """Hide window when focus is lost."""
        self.hide()
        return False

    def _on_key_press(self, widget, event):
        """Handle key press events."""
        if event.keyval == Gdk.KEY_Escape:
            self.hide()
            return True
        return False

    def refresh_ports(self):
        """Refresh the port list."""
        self.ports = get_listening_ports()
        self._update_list()
        return False

    def _update_list(self):
        """Update the displayed list based on search filter."""
        # Clear existing rows
        for child in self.port_list.get_children():
            self.port_list.remove(child)

        query = self.search_entry.get_text()
        filtered = filter_ports(self.ports, query)

        self.port_count.set_text(f"{len(filtered)} port{'s' if len(filtered) != 1 else ''}")

        if not filtered:
            empty = Gtk.Label(label="No listening ports found" if not self.ports else "No matching ports")
            empty.get_style_context().add_class("empty-state")
            row = Gtk.ListBoxRow()
            row.add(empty)
            self.port_list.add(row)
        else:
            for port_info in filtered:
                row = self._create_port_row(port_info)
                self.port_list.add(row)

        self.port_list.show_all()

    def toggle_visibility(self):
        """Toggle window visibility."""
        if self.is_visible():
            self.hide()
        else:
            self.refresh_ports()
            self.show_all()
            self.present()
            self.search_entry.grab_focus()


class PortKillerIndicator:
    """System tray indicator for Port Killer."""

    REFRESH_INTERVAL = 5000  # 5 seconds

    def __init__(self):
        self.indicator = AppIndicator3.Indicator.new(
            "linux-port-killer",
            "network-server",
            AppIndicator3.IndicatorCategory.SYSTEM_SERVICES
        )
        self.indicator.set_status(AppIndicator3.IndicatorStatus.ACTIVE)
        self.indicator.set_title("Port Killer")

        self.window = PortKillerWindow(self)
        self._build_menu()
        self._setup_auto_refresh()

        # Show window on startup
        GLib.idle_add(self._show_on_startup)

    def _build_menu(self):
        """Build the indicator menu."""
        menu = Gtk.Menu()

        # Show/Hide ports window
        show_item = Gtk.MenuItem(label="Show Ports")
        show_item.connect("activate", self._on_show_clicked)
        menu.append(show_item)

        menu.append(Gtk.SeparatorMenuItem())

        # Quit
        quit_item = Gtk.MenuItem(label="Quit")
        quit_item.connect("activate", self._on_quit)
        menu.append(quit_item)

        menu.show_all()
        self.indicator.set_menu(menu)

    def _show_on_startup(self):
        """Show window immediately on startup."""
        self.window.refresh_ports()
        self.window.show_all()
        self.window.present()
        return False  # Don't repeat

    def _setup_auto_refresh(self):
        """Setup auto-refresh timer."""
        GLib.timeout_add(self.REFRESH_INTERVAL, self._auto_refresh)

    def _auto_refresh(self) -> bool:
        """Auto-refresh callback."""
        if self.window.is_visible():
            self.window.refresh_ports()
        return True  # Keep timer running

    def _on_show_clicked(self, widget):
        """Handle show menu item click."""
        self.window.toggle_visibility()

    def _on_quit(self, widget):
        """Handle quit menu item click."""
        Gtk.main_quit()


def main():
    """Application entry point."""
    # Handle SIGINT gracefully
    signal.signal(signal.SIGINT, signal.SIG_DFL)

    # Check for required dependencies
    try:
        indicator = PortKillerIndicator()
        Gtk.main()
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
