<?php

class SilentRefreshExtension extends Minz_Extension {
    const DEFAULT_REFRESH_INTERVAL = 2;
    const DEFAULT_TITLE_MODE = 'all';

    public function init() {
        Minz_View::appendScript($this->getFileUrl('script.js'));
        $this->registerHook('js_vars', [$this, 'addVariables']);
    }

    public function addVariables($vars) {
        $vars[$this->getName()]['configuration'] = [
            'refresh_interval' => (int) $this->getUserConfigurationValue('refresh_interval', self::DEFAULT_REFRESH_INTERVAL),
            'title_mode' => $this->getUserConfigurationValue('title_mode', self::DEFAULT_TITLE_MODE),
        ];
        return $vars;
    }

    public function handleConfigureAction() {
        $this->registerTranslates();

        if (Minz_Request::isPost()) {
            // Typed accessors, not param(): upstream deprecated the untyped
            // one and it prints a notice on every save (#52). paramInt() is 0
            // for a missing or non-numeric value, and that falls back to the
            // default rather than to the 1-minute floor: an unreadable value
            // should not select the most aggressive polling there is.
            $posted = Minz_Request::paramInt('refresh_interval');
            $interval = $posted >= 1 ? min(60, $posted) : self::DEFAULT_REFRESH_INTERVAL;
            $titleMode = Minz_Request::paramString('title_mode');
            if (!in_array($titleMode, ['all', 'current'], true)) {
                $titleMode = self::DEFAULT_TITLE_MODE;
            }
            $this->setUserConfiguration([
                'refresh_interval' => $interval,
                'title_mode' => $titleMode,
            ]);
        }
    }
}
