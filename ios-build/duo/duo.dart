// GIA RD: iPhone Duo support (iOS 27.1+ reserved regions), bridged from the Runner.
// Native side: GiaDuoProbeView in ios/Runner/SceneDelegate.swift reads
// UIView.reservedRegions(kind: .division / .occlusion) in updateConstraints()
// (UIKit re-runs it whenever the regions change) and sends them on channel "gia/duo".
// Flutter's iOS embedder does not populate MediaQuery.displayFeatures (flutter#192515),
// so DuoScope republishes the active fold as a DisplayFeature: Material dialogs,
// menus, pickers and sheets then keep to one side of the fold (DisplayFeatureSubScreen).
import 'dart:ui' show DisplayFeature, DisplayFeatureType, DisplayFeatureState;

import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

class DuoRegion {
  final String kind; // 'division' (the fold) or 'occlusion' (camera etc.)
  final Rect rect; // logical pixels == UIKit points, in FlutterView coordinates
  const DuoRegion(this.kind, this.rect);
  bool get isVertical => rect.height >= rect.width;
}

class DuoModel {
  DuoModel._();
  static final DuoModel instance = DuoModel._();
  static const _ch = MethodChannel('gia/duo');
  final regions = ValueNotifier<List<DuoRegion>>(const []);
  bool _inited = false;

  void init() {
    if (_inited || kIsWeb || defaultTargetPlatform != TargetPlatform.iOS) return;
    _inited = true;
    _ch.setMethodCallHandler((call) async {
      if (call.method == 'regions') {
        final m = Map<String, dynamic>.from(call.arguments as Map);
        final list = <DuoRegion>[];
        for (final e in (m['regions'] as List? ?? const [])) {
          final r = Map<String, dynamic>.from(e as Map);
          double d(String k) => (r[k] as num).toDouble();
          list.add(DuoRegion(
              r['kind'] as String, Rect.fromLTWH(d('x'), d('y'), d('w'), d('h'))));
        }
        regions.value = list;
      }
      return null;
    });
    _ch.invokeMethod('get').catchError((_) => null);
  }
}

/// Active fold (division) from MediaQuery, if any, in global logical coordinates.
Rect? duoFold(BuildContext context) {
  for (final f in MediaQuery.of(context).displayFeatures) {
    if (f.type == DisplayFeatureType.fold &&
        f.state == DisplayFeatureState.postureHalfOpened) return f.bounds;
  }
  return null;
}

/// Wrap the app (MaterialApp.builder) so every route sees the fold.
class DuoScope extends StatelessWidget {
  final Widget child;
  const DuoScope({super.key, required this.child});
  @override
  Widget build(BuildContext context) {
    DuoModel.instance.init();
    return ValueListenableBuilder<List<DuoRegion>>(
      valueListenable: DuoModel.instance.regions,
      builder: (ctx, regs, _) {
        // Always wrap (even with no fold) so the subtree is never re-parented on fold/unfold.
        final folds = regs.where((r) => r.kind == 'division').toList();
        final mq = MediaQuery.of(ctx);
        return MediaQuery(
          data: mq.copyWith(displayFeatures: [
            ...mq.displayFeatures,
            for (final r in folds)
              DisplayFeature(
                  bounds: r.rect,
                  type: DisplayFeatureType.fold,
                  state: DisplayFeatureState.postureHalfOpened),
          ]),
          child: child,
        );
      },
    );
  }
}

/// Two panes, following Apple's split arrangement: side by side when wider than tall,
/// stacked otherwise; when the fold is active each pane sits wholly on one side of it.
/// [DuoSplit.wanted] is true on the inner display in landscape (regular width) or
/// whenever the fold is active; otherwise callers keep their single-pane layout.
class DuoSplit extends StatefulWidget {
  final Widget primary;
  final Widget secondary;
  const DuoSplit({super.key, required this.primary, required this.secondary});

  static bool wanted(BuildContext context, BoxConstraints c) =>
      duoFold(context) != null || (c.maxWidth >= 600 && c.maxWidth > c.maxHeight);

  @override
  State<DuoSplit> createState() => _DuoSplitState();
}

class _DuoSplitState extends State<DuoSplit> {
  Offset _origin = Offset.zero;

  void _measure() {
    final box = context.findRenderObject() as RenderBox?;
    if (box == null || !box.hasSize) return;
    final o = box.localToGlobal(Offset.zero);
    if (o != _origin) setState(() => _origin = o);
  }

  @override
  Widget build(BuildContext context) {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) _measure();
    });
    final fold = duoFold(context);
    return LayoutBuilder(builder: (ctx, c) {
      final w = c.maxWidth, h = c.maxHeight;
      if (fold != null) {
        final f = fold.shift(-_origin);
        if (fold.height >= fold.width) {
          final a = f.left.clamp(0.0, w), b = (w - f.right).clamp(0.0, w);
          return Row(children: [
            SizedBox(width: a, child: widget.primary),
            SizedBox(width: (w - a - b).clamp(0.0, w)),
            SizedBox(width: b, child: widget.secondary),
          ]);
        }
        final a = f.top.clamp(0.0, h), b = (h - f.bottom).clamp(0.0, h);
        return Column(children: [
          SizedBox(height: a, child: widget.primary),
          SizedBox(height: (h - a - b).clamp(0.0, h)),
          SizedBox(height: b, child: widget.secondary),
        ]);
      }
      final row = w > h;
      final children = [
        Expanded(child: widget.primary),
        row ? const VerticalDivider(width: 1) : const Divider(height: 1),
        Expanded(child: widget.secondary),
      ];
      return row ? Row(children: children) : Column(children: children);
    });
  }
}

/// Keeps a full-width control bar off the fold: with a vertical fold active
/// it is confined to the trailing half (where Apple's overlay arrangement puts controls).
Widget duoHingeSafeBar(BuildContext context, Widget bar) {
  final fold = duoFold(context);
  if (fold == null || fold.height < fold.width) return bar;
  final w = MediaQuery.of(context).size.width;
  final trailing = (w - fold.right).clamp(0.0, w);
  return Align(
      alignment: Alignment.bottomRight,
      child: SizedBox(width: trailing, child: bar));
}
