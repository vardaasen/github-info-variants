"""Logging functionality with Python 3.14 t-string support."""
import logging
from typing import Any, Dict
from string.templatelib import Template
from github_repo_manager.models import TemplateMessage


class LogContext:
    def __init__(self):
        self._data = {}

    def username(self, value: str):
        self._data['username'] = value
        return self

    def count(self, value: int):
        self._data['count'] = value
        return self

    def search_term(self, value: str):
        self._data['search_term'] = value
        return self

    def error(self, value: str):
        self._data['error'] = value
        return self

    def url(self, value: str):
        self._data['url'] = value
        return self

    def db_path(self, value: str):
        self._data['db_path'] = value
        return self

    def build(self):
        return self._data


def log_context():
    return LogContext()


class Logger:
    def __init__(self, name: str = __name__, verbose_level: int = 0):
        self.logger = logging.getLogger(name)
        self.verbose_level = verbose_level

        # Configure logging based on verbosity level
        if verbose_level >= 2:
            level = logging.DEBUG
            show_logger_output = True
        elif verbose_level >= 1:
            level = logging.INFO
            show_logger_output = True
        else:
            level = logging.WARNING
            show_logger_output = False

        self.logger.setLevel(level)
        self.show_logger_output = show_logger_output

        # Only add handler if we want to show logging output
        if show_logger_output and not self.logger.handlers:
            handler = logging.StreamHandler()

            if verbose_level >= 2:
                # Detailed format for debug mode
                formatter = logging.Formatter(
                    '%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s'
                )
            else:
                # Simpler format for info mode
                formatter = logging.Formatter('%(levelname)s: %(message)s')

            handler.setFormatter(formatter)
            self.logger.addHandler(handler)

    def _process_template_message(self, template: Template) -> str:
        """Process t-string template safely for logging."""
        msg = TemplateMessage(template)
        context = msg.context_dict

        if context and self.verbose_level >= 2:
            # Show context only in debug mode (vv)
            context_parts = []
            for k, v in context.items():
                if isinstance(v, str) and len(v) > 50:
                    context_parts.append(f"{k}={v[:47]}...")
                else:
                    context_parts.append(f"{k}={v!r}")
            return f"{msg.message} | {', '.join(context_parts)}"
        return msg.message

    def verbose_t(self, template: Template):
        """Log verbose details (only shown in -vv mode)."""
        if self.verbose_level >= 2:
            formatted = self._process_template_message(template)
            print(f"  VERBOSE: {formatted}")

    def info_t(self, template: Template):
        """Log info with t-string template (shown in -v and -vv modes)."""
        if self.show_logger_output:
            formatted = self._process_template_message(template)
            self.logger.info(formatted)

    def debug_t(self, template: Template):
        """Log debug with t-string template (only in -vv mode)."""
        if self.verbose_level >= 2:
            formatted = self._process_template_message(template)
            self.logger.debug(formatted)

    def error_t(self, template: Template):
        """Log error with t-string template (always shown)."""
        formatted = self._process_template_message(template)
        self.logger.error(formatted)