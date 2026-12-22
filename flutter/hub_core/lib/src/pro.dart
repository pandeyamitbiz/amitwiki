import 'package:purchases_flutter/purchases_flutter.dart';

/// Pro through Google Play Billing, handled by RevenueCat. Hero apps only.
/// The server learns about purchases from RevenueCat's webhook, not from the app.
class HubPro {
  HubPro({required this.apiKey, required this.entitlement});
  final String apiKey;
  final String entitlement;
  bool isPro = false;

  Future<void> init(String installId) async {
    await Purchases.configure(PurchasesConfiguration(apiKey)..appUserID = installId);
    await refresh();
  }

  Future<bool> refresh() async {
    try {
      final info = await Purchases.getCustomerInfo();
      isPro = info.entitlements.active.containsKey(entitlement);
    } catch (_) {}
    return isPro;
  }

  /// The packages to show on the paywall (one-time unlock and/or yearly).
  Future<List<Package>> packages() async {
    final offerings = await Purchases.getOfferings();
    return offerings.current?.availablePackages ?? const [];
  }

  Future<bool> buy(Package p) async {
    try {
      final result = await Purchases.purchase(PurchaseParams.package(p));
      isPro = result.customerInfo.entitlements.active.containsKey(entitlement);
    } catch (_) {}
    return isPro;
  }

  Future<bool> restore() async {
    try {
      final info = await Purchases.restorePurchases();
      isPro = info.entitlements.active.containsKey(entitlement);
    } catch (_) {}
    return isPro;
  }
}
