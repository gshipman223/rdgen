#!/usr/bin/env python3
"""GIA RD iOS: iPhone Duo layout patches (applied after customize-ios.py on a fresh tree).
usage: duo-patch.py <rustdesk_src>"""
import os, sys, shutil
RD = sys.argv[1]; K = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'duo')
F = lambda *p: os.path.join(RD, *p)

def sub(path, old, new, count=1):
    s = open(path).read()
    if old not in s: sys.exit(f"duo-patch: anchor not found in {path}: {old[:60]!r}")
    open(path, 'w').write(s.replace(old, new, count))

# 1. Dart: Duo model, scope, split layout, hinge-safe bar
shutil.copy(os.path.join(K, 'duo.dart'), F('flutter/lib/mobile/duo.dart'))

# 2. Native bridge in SceneDelegate.swift (already a Runner target member)
sd = F('flutter/ios/Runner/SceneDelegate.swift')
s = open(sd).read()
if 'import Flutter' not in s: s = s.replace('import UIKit', 'import UIKit\nimport Flutter', 1)
s += open(os.path.join(K, 'DuoBridge.swift.txt')).read()
open(sd, 'w').write(s)
sub(sd, "      window: window, launchURL: connectionOptions.urlContexts.first?.url)\n",
        "      window: window, launchURL: connectionOptions.urlContexts.first?.url)\n"
        "    GiaDuoProbeView.attach(to: window)\n")

# 3. App-wide: publish the fold to MediaQuery.displayFeatures (non-Android builder)
m = F('flutter/lib/main.dart')
sub(m, "import 'mobile/pages/home_page.dart';", "import 'mobile/pages/home_page.dart';\nimport 'mobile/duo.dart';")
sub(m, "                  child = _keepScaleBuilder(context, child);\n",
       "                  child = _keepScaleBuilder(context, child);\n"
       "                  if (isIOS) child = DuoScope(child: child);\n")

# 4. Home: two panes (connection/address book | settings) on the inner display or at the fold
h = F('flutter/lib/mobile/pages/home_page.dart')
sub(h, "import 'connection_page.dart';", "import 'connection_page.dart';\nimport '../duo.dart';")
sub(h, """  @override
  Widget build(BuildContext context) {
    return WillPopScope(""", """  @override
  Widget build(BuildContext context) {
    return LayoutBuilder(builder: (context, c) {
      if (isIOS && _pages.length == 2 && DuoSplit.wanted(context, c)) {
        return Scaffold(
          appBar: AppBar(centerTitle: true, title: appTitle(),
              actions: _pages.first.appBarActions),
          body: DuoSplit(primary: _pages.first, secondary: _pages.last),
        );
      }
      return _buildSinglePane(context);
    });
  }

  Widget _buildSinglePane(BuildContext context) {
    return WillPopScope(""")

# 5. Remote session: re-fit the canvas on every size change (fold/unfold changes size
#    without changing orientation) and keep the toolbar off the fold.
r = F('flutter/lib/mobile/pages/remote_page.dart')
sub(r, "import 'package:flutter_keyboard_visibility/flutter_keyboard_visibility.dart';",
       "import 'package:flutter_keyboard_visibility/flutter_keyboard_visibility.dart';\nimport '../duo.dart';")
sub(r, "  Orientation? _currentOrientation;", "  Orientation? _currentOrientation;\n  Size? _duoLastSize;")
sub(r, "                              if (_currentOrientation != orientation) {",
       "                              final duoSize = MediaQuery.sizeOf(ctx);\n"
       "                              if (_currentOrientation != orientation ||\n"
       "                                  _duoLastSize != duoSize) {\n"
       "                                _duoLastSize = duoSize;")
sub(r, "          ? getBottomAppBar()\n", "          ? duoHingeSafeBar(context, getBottomAppBar())\n")
print("duo-patch: OK")
