#!/usr/bin/env python3
"""Linux Port Killer - Main application entry point."""

import signal
import sys
import threading

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("AppIndicator3", "0.1")

from gi.repository import Gtk, GLib, AppIndicator3, Gdk, Pango

from .port_scanner import get_listening_ports, kill_process, filter_ports, PortInfo


class PortKillerWindow(Gtk.Window):
    """Main popup window showing listening ports."""

    def __init__(self, indicator: "PortKillerIndicator"):
        super().__init__(title="PortKiller")
        self.indicator = indicator
        self.ports: list[PortInfo] = []
        self.killing_pids: set[int] = set()  # Track processes being killed

        self.set_default_size(380, 450)
        self.set_position(Gtk.WindowPosition.CENTER)
        self.set_type_hint(Gdk.WindowTypeHint.POPUP_MENU)
        self.set_keep_above(True)
        self.set_decorated(False)
        self.set_resizable(False)

        # Make window rounded
        self.set_app_paintable(True)
        screen = self.get_screen()
        visual = screen.get_rgba_visual()
        if visual:
            self.set_visual(visual)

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

        # Main container with rounded corners
        self.main_frame = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.main_frame.get_style_context().add_class("main-window")
        self.add(self.main_frame)

        # Header
        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        header.get_style_context().add_class("header")
        header.set_margin_start(16)
        header.set_margin_end(16)
        header.set_margin_top(14)
        header.set_margin_bottom(10)

        # Icon placeholder (globe icon)
        icon_label = Gtk.Label(label="🌐")
        icon_label.set_margin_end(4)
        header.pack_start(icon_label, False, False, 0)

        # Title
        title = Gtk.Label(label="PortKiller")
        title.get_style_context().add_class("title")
        header.pack_start(title, False, False, 0)

        # Spacer
        header.pack_start(Gtk.Box(), True, True, 0)

        # Refresh button
        self.refresh_btn = Gtk.Button(label="↻")
        self.refresh_btn.get_style_context().add_class("icon-btn")
        self.refresh_btn.connect("clicked", lambda _: self.refresh_ports())
        self.refresh_btn.set_tooltip_text("Refresh")
        header.pack_start(self.refresh_btn, False, False, 0)

        # Port count badge
        self.port_count = Gtk.Label(label="0")
        self.port_count.get_style_context().add_class("port-count")
        header.pack_start(self.port_count, False, False, 0)

        self.main_frame.pack_start(header, False, False, 0)

        # Search entry
        search_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        search_box.set_margin_start(16)
        search_box.set_margin_end(16)
        search_box.set_margin_bottom(12)

        search_icon = Gtk.Label(label="🔍")
        search_icon.get_style_context().add_class("search-icon")

        self.search_entry = Gtk.Entry()
        self.search_entry.set_placeholder_text("Search port or process...")
        self.search_entry.connect("changed", self._on_search_changed)
        self.search_entry.get_style_context().add_class("search-entry")

        search_container = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        search_container.get_style_context().add_class("search-container")
        search_container.pack_start(search_icon, False, False, 8)
        search_container.pack_start(self.search_entry, True, True, 0)

        search_box.pack_start(search_container, True, True, 0)
        self.main_frame.pack_start(search_box, False, False, 0)

        # Scrollable port list
        scrolled = Gtk.ScrolledWindow()
        scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scrolled.set_margin_start(12)
        scrolled.set_margin_end(12)
        scrolled.get_style_context().add_class("scrolled-window")

        self.port_list = Gtk.ListBox()
        self.port_list.set_selection_mode(Gtk.SelectionMode.NONE)
        self.port_list.get_style_context().add_class("port-list")
        scrolled.add(self.port_list)

        self.main_frame.pack_start(scrolled, True, True, 0)

        # Footer
        footer = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        footer.set_margin_start(16)
        footer.set_margin_end(16)
        footer.set_margin_bottom(12)
        footer.set_margin_top(12)
        footer.get_style_context().add_class("footer")

        # Center the buttons
        footer.pack_start(Gtk.Box(), True, True, 0)

        # Refresh button
        refresh_footer_btn = Gtk.Button()
        refresh_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        refresh_box.pack_start(Gtk.Label(label="↻"), False, False, 0)
        refresh_box.pack_start(Gtk.Label(label="Refresh"), False, False, 0)
        refresh_footer_btn.add(refresh_box)
        refresh_footer_btn.get_style_context().add_class("footer-btn")
        refresh_footer_btn.connect("clicked", lambda _: self.refresh_ports())
        footer.pack_start(refresh_footer_btn, False, False, 0)

        # Kill All button
        kill_all_btn = Gtk.Button()
        kill_all_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        kill_all_box.pack_start(Gtk.Label(label="⊗"), False, False, 0)
        kill_all_label = Gtk.Label(label="Kill All")
        kill_all_label.get_style_context().add_class("kill-all-text")
        kill_all_box.pack_start(kill_all_label, False, False, 0)
        kill_all_btn.add(kill_all_box)
        kill_all_btn.get_style_context().add_class("kill-all-btn")
        kill_all_btn.connect("clicked", self._on_kill_all_clicked)
        footer.pack_start(kill_all_btn, False, False, 0)

        footer.pack_start(Gtk.Box(), True, True, 0)

        self.main_frame.pack_start(footer, False, False, 0)

        # Quit section
        quit_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        quit_box.set_margin_start(16)
        quit_box.set_margin_bottom(14)

        quit_btn = Gtk.Button(label="Quit")
        quit_btn.get_style_context().add_class("quit-btn")
        quit_btn.connect("clicked", lambda _: Gtk.main_quit())
        quit_box.pack_start(quit_btn, False, False, 0)

        self.main_frame.pack_start(quit_box, False, False, 0)

    def _get_css(self) -> str:
        """Return CSS styles for the window."""
        return """
            .main-window {
                background-color: rgba(30, 35, 45, 0.95);
                border-radius: 16px;
                border: 1px solid rgba(255, 255, 255, 0.1);
            }

            .header {
                border-bottom: 1px solid rgba(255, 255, 255, 0.05);
            }

            .title {
                font-size: 16px;
                font-weight: 600;
                color: #ffffff;
            }

            .icon-btn {
                background: transparent;
                border: none;
                color: #8b949e;
                font-size: 16px;
                padding: 4px 8px;
                min-width: 0;
            }

            .icon-btn:hover {
                color: #ffffff;
            }

            .port-count {
                font-size: 13px;
                color: #8b949e;
                background-color: rgba(255, 255, 255, 0.1);
                padding: 2px 10px;
                border-radius: 10px;
                min-width: 20px;
            }

            .search-container {
                background-color: rgba(255, 255, 255, 0.05);
                border-radius: 8px;
                border: 1px solid rgba(255, 255, 255, 0.1);
            }

            .search-icon {
                color: #6b7280;
                font-size: 12px;
            }

            .search-entry {
                background: transparent;
                border: none;
                color: #ffffff;
                font-size: 13px;
                padding: 8px 0;
            }

            .search-entry:focus {
                box-shadow: none;
                outline: none;
            }

            .scrolled-window {
                background: transparent;
            }

            .port-list {
                background-color: transparent;
            }

            .port-list row {
                background: transparent;
                padding: 0;
                margin: 2px 0;
            }

            .port-list row:hover {
                background: transparent;
            }

            .port-row {
                background-color: transparent;
                padding: 8px 12px;
                border-radius: 8px;
                margin: 2px 4px;
            }

            .port-row:hover {
                background-color: rgba(255, 255, 255, 0.05);
            }

            .status-dot {
                color: #22c55e;
                font-size: 10px;
            }

            .port-number {
                font-size: 14px;
                font-weight: 600;
                color: #22d3ee;
                font-family: monospace;
                min-width: 60px;
            }

            .process-name {
                font-size: 13px;
                color: #ffffff;
            }

            .pid-label {
                font-size: 12px;
                color: #6b7280;
                font-family: monospace;
            }

            .kill-btn {
                background: transparent;
                border: none;
                color: #ef4444;
                font-size: 18px;
                padding: 8px 12px;
                min-width: 32px;
                min-height: 32px;
            }

            .kill-btn:hover {
                color: #ff6b6b;
                background-color: rgba(239, 68, 68, 0.1);
                border-radius: 6px;
            }

            .port-row-hover {
                background-color: rgba(255, 255, 255, 0.05);
            }

            .kill-btn.confirmed {
                color: #22c55e;
            }

            .kill-btn.killing {
                color: #f59e0b;
            }

            .footer {
                border-top: 1px solid rgba(255, 255, 255, 0.05);
            }

            .footer-btn {
                background: transparent;
                border: none;
                color: #8b949e;
                font-size: 13px;
                padding: 6px 12px;
            }

            .footer-btn:hover {
                color: #ffffff;
            }

            .kill-all-btn {
                background: transparent;
                border: none;
                color: #8b949e;
                font-size: 13px;
                padding: 6px 12px;
            }

            .kill-all-btn:hover {
                color: #ef4444;
            }

            .kill-all-text {
                color: #ef4444;
            }

            .quit-btn {
                background: transparent;
                border: none;
                color: #6b7280;
                font-size: 13px;
                padding: 4px 0;
            }

            .quit-btn:hover {
                color: #ffffff;
            }

            .empty-state {
                color: #6b7280;
                font-size: 13px;
                padding: 40px;
            }

            .spinner {
                color: #f59e0b;
            }
        """

    def _create_port_row(self, port_info: PortInfo) -> Gtk.ListBoxRow:
        """Create a row widget for a port."""
        row = Gtk.ListBoxRow()
        row.get_style_context().add_class("port-row-container")

        # EventBox to capture hover events
        event_box = Gtk.EventBox()
        event_box.set_above_child(False)

        hbox = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        hbox.get_style_context().add_class("port-row")

        # Green status dot
        status_dot = Gtk.Label(label="●")
        status_dot.get_style_context().add_class("status-dot")
        hbox.pack_start(status_dot, False, False, 0)

        # Port number
        port_label = Gtk.Label(label=f":{port_info.port}")
        port_label.get_style_context().add_class("port-number")
        port_label.set_xalign(0)
        port_label.set_width_chars(6)
        hbox.pack_start(port_label, False, False, 0)

        # Process name
        name_label = Gtk.Label(label=port_info.process_name)
        name_label.get_style_context().add_class("process-name")
        name_label.set_xalign(0)
        name_label.set_ellipsize(Pango.EllipsizeMode.END)
        name_label.set_max_width_chars(15)
        hbox.pack_start(name_label, True, True, 0)

        # PID
        pid_label = Gtk.Label(label=f"PID {port_info.pid}")
        pid_label.get_style_context().add_class("pid-label")
        hbox.pack_start(pid_label, False, False, 0)

        # Kill button (X icon, hidden by default, shown on hover)
        kill_btn = Gtk.Button(label="✕")
        kill_btn.get_style_context().add_class("kill-btn")
        kill_btn.set_relief(Gtk.ReliefStyle.NONE)
        kill_btn.set_no_show_all(True)  # Don't show by default
        kill_btn.connect("clicked", self._on_kill_clicked, port_info, kill_btn)
        kill_btn.connect("realize", self._set_pointer_cursor)
        hbox.pack_start(kill_btn, False, False, 0)

        # Connect hover events
        event_box.connect("enter-notify-event", self._on_row_enter, kill_btn, hbox)
        event_box.connect("leave-notify-event", self._on_row_leave, kill_btn, hbox)
        event_box.add_events(Gdk.EventMask.ENTER_NOTIFY_MASK | Gdk.EventMask.LEAVE_NOTIFY_MASK)

        event_box.add(hbox)

        # Store reference for state management
        row.kill_btn = kill_btn
        row.port_info = port_info

        row.add(event_box)
        return row

    def _set_pointer_cursor(self, widget):
        """Set pointer cursor on widget."""
        cursor = Gdk.Cursor.new_from_name(widget.get_display(), "pointer")
        widget.get_window().set_cursor(cursor)

    def _on_row_enter(self, widget, event, kill_btn, hbox):
        """Show kill button on hover."""
        kill_btn.show()
        hbox.get_style_context().add_class("port-row-hover")
        return False

    def _on_row_leave(self, widget, event, kill_btn, hbox):
        """Hide kill button when not hovering."""
        # Check if we're actually leaving the row (not just entering a child widget)
        if event.detail == Gdk.NotifyType.INFERIOR:
            return False

        # Don't hide if button is in confirmed or killing state
        style = kill_btn.get_style_context()
        if "confirmed" not in style.list_classes() and "killing" not in style.list_classes():
            kill_btn.hide()
        hbox.get_style_context().remove_class("port-row-hover")
        return False

    def _on_kill_clicked(self, button: Gtk.Button, port_info: PortInfo, kill_btn: Gtk.Button):
        """Handle kill button click."""
        # First click: confirm (green)
        if "confirmed" not in button.get_style_context().list_classes():
            button.get_style_context().add_class("confirmed")
            button.set_label("✓")
            # Reset after 2 seconds if not clicked again
            GLib.timeout_add(2000, self._reset_kill_button, button)
            return

        # Second click: kill
        button.get_style_context().remove_class("confirmed")
        button.get_style_context().add_class("killing")
        button.set_label("◌")  # Spinner-like
        self.killing_pids.add(port_info.pid)

        # Kill in background thread
        def do_kill():
            success = kill_process(port_info.pid)
            GLib.idle_add(self._on_kill_complete, port_info.pid, success)

        thread = threading.Thread(target=do_kill)
        thread.daemon = True
        thread.start()

    def _reset_kill_button(self, button: Gtk.Button) -> bool:
        """Reset kill button to default state."""
        if "confirmed" in button.get_style_context().list_classes():
            button.get_style_context().remove_class("confirmed")
            button.set_label("✕")
        return False  # Don't repeat

    def _on_kill_complete(self, pid: int, success: bool):
        """Handle kill completion."""
        self.killing_pids.discard(pid)
        if success:
            GLib.timeout_add(300, self.refresh_ports)
        else:
            dialog = Gtk.MessageDialog(
                transient_for=self,
                modal=True,
                message_type=Gtk.MessageType.ERROR,
                buttons=Gtk.ButtonsType.OK,
                text=f"Impossible de terminer le processus {pid}"
            )
            dialog.format_secondary_text(
                "Vous n'avez peut-etre pas les permissions necessaires. "
                "Essayez d'executer l'application avec sudo."
            )
            dialog.run()
            dialog.destroy()
            self.refresh_ports()

    def _on_kill_all_clicked(self, button: Gtk.Button):
        """Handle kill all button click."""
        if not self.ports:
            return

        dialog = Gtk.MessageDialog(
            transient_for=self,
            modal=True,
            message_type=Gtk.MessageType.WARNING,
            buttons=Gtk.ButtonsType.YES_NO,
            text="Kill all processes?"
        )
        dialog.format_secondary_text(
            f"This will terminate {len(self.ports)} process(es)."
        )
        response = dialog.run()
        dialog.destroy()

        if response == Gtk.ResponseType.YES:
            for port_info in self.ports:
                kill_process(port_info.pid)
            GLib.timeout_add(500, self.refresh_ports)

    def _on_search_changed(self, entry: Gtk.Entry):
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

        self.port_count.set_text(str(len(filtered)))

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
