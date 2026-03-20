"""
Test suite — YLD Azure AKS GitOps Platform POC

Validates:
  1. Terraform / OpenTofu module structure (AKS, ACR, Key Vault)
  2. ArgoCD GitOps configuration (App of Apps, ApplicationSet, Rollouts)
  3. Kubernetes stateful workload manifests (PostgreSQL, Backup CronJob)
  4. Prometheus SLO recording rules and alert coverage
  5. Integration checks across all modules
"""

import os
import yaml
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


# ─── Module 1: Terraform ──────────────────────────────────────────────────────

class TestTerraform:

    def test_main_tf_exists(self):
        assert os.path.exists(os.path.join(ROOT, "terraform", "main.tf"))

    def test_variables_tf_exists(self):
        assert os.path.exists(os.path.join(ROOT, "terraform", "variables.tf"))

    def test_outputs_tf_exists(self):
        assert os.path.exists(os.path.join(ROOT, "terraform", "outputs.tf"))

    def test_main_tf_has_aks_cluster(self):
        with open(os.path.join(ROOT, "terraform", "main.tf")) as f:
            content = f.read()
        assert "azurerm_kubernetes_cluster" in content, "AKS cluster must be provisioned"

    def test_main_tf_has_acr(self):
        with open(os.path.join(ROOT, "terraform", "main.tf")) as f:
            content = f.read()
        assert "azurerm_container_registry" in content, "Azure Container Registry must be defined"

    def test_main_tf_has_key_vault(self):
        with open(os.path.join(ROOT, "terraform", "main.tf")) as f:
            content = f.read()
        assert "azurerm_key_vault" in content, "Azure Key Vault must be defined for secret management"

    def test_main_tf_has_log_analytics(self):
        with open(os.path.join(ROOT, "terraform", "main.tf")) as f:
            content = f.read()
        assert "azurerm_log_analytics_workspace" in content, "Log Analytics must be configured for AKS monitoring"

    def test_main_tf_has_user_node_pool(self):
        with open(os.path.join(ROOT, "terraform", "main.tf")) as f:
            content = f.read()
        assert "azurerm_kubernetes_cluster_node_pool" in content, "Separate user node pool must be defined"

    def test_main_tf_has_workload_identity(self):
        with open(os.path.join(ROOT, "terraform", "main.tf")) as f:
            content = f.read()
        assert "workload_identity_enabled" in content, "Workload Identity must be enabled for IRSA-equivalent"

    def test_main_tf_has_key_vault_csi(self):
        with open(os.path.join(ROOT, "terraform", "main.tf")) as f:
            content = f.read()
        assert "key_vault_secrets_provider" in content, "Key Vault CSI provider must be enabled"

    def test_main_tf_has_calico_network_policy(self):
        with open(os.path.join(ROOT, "terraform", "main.tf")) as f:
            content = f.read()
        assert "calico" in content.lower() or "network_policy" in content, "Network policy must be configured"

    def test_main_tf_has_acr_role_assignment(self):
        with open(os.path.join(ROOT, "terraform", "main.tf")) as f:
            content = f.read()
        assert "AcrPull" in content, "AKS must have ACR pull role assignment"

    def test_outputs_has_cluster_fqdn(self):
        with open(os.path.join(ROOT, "terraform", "outputs.tf")) as f:
            content = f.read()
        assert "cluster_fqdn" in content or "fqdn" in content

    def test_outputs_has_oidc_issuer(self):
        with open(os.path.join(ROOT, "terraform", "outputs.tf")) as f:
            content = f.read()
        assert "oidc_issuer" in content


# ─── Module 2: ArgoCD GitOps ──────────────────────────────────────────────────

class TestArgoCDGitOps:

    def _load_yaml(self, path):
        with open(path) as f:
            return list(yaml.safe_load_all(f))

    def test_app_of_apps_exists(self):
        assert os.path.exists(os.path.join(ROOT, "argocd", "app-of-apps.yaml"))

    def test_applicationset_exists(self):
        assert os.path.exists(os.path.join(ROOT, "argocd", "applicationset.yaml"))

    def test_rollout_bluegreen_exists(self):
        assert os.path.exists(os.path.join(ROOT, "argocd", "rollout-bluegreen.yaml"))

    def test_app_of_apps_is_application_kind(self):
        docs = self._load_yaml(os.path.join(ROOT, "argocd", "app-of-apps.yaml"))
        apps = [d for d in docs if d and d.get("kind") == "Application"]
        assert len(apps) >= 1, "App of Apps must define an ArgoCD Application"

    def test_app_of_apps_has_auto_sync(self):
        docs = self._load_yaml(os.path.join(ROOT, "argocd", "app-of-apps.yaml"))
        apps = [d for d in docs if d and d.get("kind") == "Application"]
        for app in apps:
            sync_policy = app.get("spec", {}).get("syncPolicy", {})
            assert "automated" in sync_policy, "ArgoCD Application must have automated sync enabled"

    def test_app_of_apps_has_self_heal(self):
        docs = self._load_yaml(os.path.join(ROOT, "argocd", "app-of-apps.yaml"))
        apps = [d for d in docs if d and d.get("kind") == "Application"]
        for app in apps:
            automated = app.get("spec", {}).get("syncPolicy", {}).get("automated", {})
            assert automated.get("selfHeal") is True, "selfHeal must be enabled to prevent config drift"

    def test_applicationset_has_multi_env_generators(self):
        docs = self._load_yaml(os.path.join(ROOT, "argocd", "applicationset.yaml"))
        appsets = [d for d in docs if d and d.get("kind") == "ApplicationSet"]
        assert len(appsets) >= 1, "ApplicationSet must be defined"
        generators = appsets[0].get("spec", {}).get("generators", [])
        assert len(generators) >= 1, "ApplicationSet must have generators"

    def test_applicationset_has_staging_and_production(self):
        with open(os.path.join(ROOT, "argocd", "applicationset.yaml")) as f:
            content = f.read()
        assert "staging" in content, "ApplicationSet must include staging environment"
        assert "production" in content, "ApplicationSet must include production environment"

    def test_rollout_is_blue_green(self):
        docs = self._load_yaml(os.path.join(ROOT, "argocd", "rollout-bluegreen.yaml"))
        rollouts = [d for d in docs if d and d.get("kind") == "Rollout"]
        assert len(rollouts) >= 1, "Argo Rollout must be defined"
        strategy = rollouts[0].get("spec", {}).get("strategy", {})
        assert "blueGreen" in strategy, "Blue/Green strategy must be configured"

    def test_rollout_has_analysis_template(self):
        docs = self._load_yaml(os.path.join(ROOT, "argocd", "rollout-bluegreen.yaml"))
        templates = [d for d in docs if d and d.get("kind") == "AnalysisTemplate"]
        assert len(templates) >= 1, "AnalysisTemplate must be defined for automated promotion gates"

    def test_rollout_has_pre_promotion_analysis(self):
        docs = self._load_yaml(os.path.join(ROOT, "argocd", "rollout-bluegreen.yaml"))
        rollouts = [d for d in docs if d and d.get("kind") == "Rollout"]
        strategy = rollouts[0].get("spec", {}).get("strategy", {}).get("blueGreen", {})
        assert "prePromotionAnalysis" in strategy, "Pre-promotion analysis must be configured"

    def test_rollout_has_preview_service(self):
        docs = self._load_yaml(os.path.join(ROOT, "argocd", "rollout-bluegreen.yaml"))
        rollouts = [d for d in docs if d and d.get("kind") == "Rollout"]
        blue_green = rollouts[0].get("spec", {}).get("strategy", {}).get("blueGreen", {})
        assert "previewService" in blue_green, "Preview service must be defined for blue/green"


# ─── Module 3: Stateful Workloads ─────────────────────────────────────────────

class TestStatefulWorkloads:

    def _load_yaml(self, path):
        with open(path) as f:
            return list(yaml.safe_load_all(f))

    def test_postgres_statefulset_exists(self):
        assert os.path.exists(
            os.path.join(ROOT, "kubernetes", "stateful", "postgres-statefulset.yaml")
        )

    def test_backup_cronjob_exists(self):
        assert os.path.exists(
            os.path.join(ROOT, "kubernetes", "stateful", "backup-cronjob.yaml")
        )

    def test_statefulset_defined(self):
        docs = self._load_yaml(
            os.path.join(ROOT, "kubernetes", "stateful", "postgres-statefulset.yaml")
        )
        statefulsets = [d for d in docs if d and d.get("kind") == "StatefulSet"]
        assert len(statefulsets) >= 1, "StatefulSet must be defined"

    def test_statefulset_has_volume_claim_template(self):
        docs = self._load_yaml(
            os.path.join(ROOT, "kubernetes", "stateful", "postgres-statefulset.yaml")
        )
        statefulsets = [d for d in docs if d and d.get("kind") == "StatefulSet"]
        ss = statefulsets[0]
        assert "volumeClaimTemplates" in ss["spec"], "StatefulSet must have volumeClaimTemplates for persistent storage"

    def test_statefulset_uses_headless_service(self):
        docs = self._load_yaml(
            os.path.join(ROOT, "kubernetes", "stateful", "postgres-statefulset.yaml")
        )
        statefulsets = [d for d in docs if d and d.get("kind") == "StatefulSet"]
        ss = statefulsets[0]
        assert "serviceName" in ss["spec"], "StatefulSet must reference a headless service"

    def test_statefulset_has_prometheus_exporter_sidecar(self):
        docs = self._load_yaml(
            os.path.join(ROOT, "kubernetes", "stateful", "postgres-statefulset.yaml")
        )
        statefulsets = [d for d in docs if d and d.get("kind") == "StatefulSet"]
        containers = statefulsets[0]["spec"]["template"]["spec"]["containers"]
        exporter_containers = [c for c in containers if "exporter" in c["name"].lower() or "metrics" in c.get("ports", [{}])[0].get("name", "")]
        assert len(exporter_containers) >= 1, "Prometheus exporter sidecar must be present"

    def test_statefulset_has_key_vault_csi_volume(self):
        docs = self._load_yaml(
            os.path.join(ROOT, "kubernetes", "stateful", "postgres-statefulset.yaml")
        )
        statefulsets = [d for d in docs if d and d.get("kind") == "StatefulSet"]
        volumes = statefulsets[0]["spec"]["template"]["spec"].get("volumes", [])
        csi_volumes = [v for v in volumes if v.get("csi", {}).get("driver") == "secrets-store.csi.k8s.io"]
        assert len(csi_volumes) >= 1, "Key Vault CSI volume must be mounted for secret injection"

    def test_statefulset_runs_as_non_root(self):
        docs = self._load_yaml(
            os.path.join(ROOT, "kubernetes", "stateful", "postgres-statefulset.yaml")
        )
        statefulsets = [d for d in docs if d and d.get("kind") == "StatefulSet"]
        sec_ctx = statefulsets[0]["spec"]["template"]["spec"].get("securityContext", {})
        assert sec_ctx.get("runAsNonRoot") is True, "Pods must run as non-root user"

    def test_backup_cronjob_defined(self):
        docs = self._load_yaml(
            os.path.join(ROOT, "kubernetes", "stateful", "backup-cronjob.yaml")
        )
        cronjobs = [d for d in docs if d and d.get("kind") == "CronJob"]
        assert len(cronjobs) >= 1, "Backup CronJob must be defined"

    def test_backup_cronjob_has_schedule(self):
        docs = self._load_yaml(
            os.path.join(ROOT, "kubernetes", "stateful", "backup-cronjob.yaml")
        )
        cronjobs = [d for d in docs if d and d.get("kind") == "CronJob"]
        schedule = cronjobs[0].get("spec", {}).get("schedule", "")
        assert schedule, "CronJob must have a schedule"

    def test_backup_cronjob_forbids_concurrency(self):
        docs = self._load_yaml(
            os.path.join(ROOT, "kubernetes", "stateful", "backup-cronjob.yaml")
        )
        cronjobs = [d for d in docs if d and d.get("kind") == "CronJob"]
        policy = cronjobs[0].get("spec", {}).get("concurrencyPolicy", "")
        assert policy == "Forbid", "Backup CronJob must not allow concurrent runs"


# ─── Module 4: Prometheus SLO Rules ───────────────────────────────────────────

class TestSLORules:

    def test_slo_rules_file_exists(self):
        assert os.path.exists(
            os.path.join(ROOT, "observability", "slo-recording-rules.yaml")
        )

    def test_slo_rules_is_prometheus_rule_kind(self):
        with open(os.path.join(ROOT, "observability", "slo-recording-rules.yaml")) as f:
            docs = list(yaml.safe_load_all(f))
        prom_rules = [d for d in docs if d and d.get("kind") == "PrometheusRule"]
        assert len(prom_rules) >= 1, "SLO file must define a PrometheusRule"

    def test_slo_has_success_rate_recording_rule(self):
        with open(os.path.join(ROOT, "observability", "slo-recording-rules.yaml")) as f:
            content = f.read()
        assert "success_rate" in content, "SLO recording rule for success rate must be defined"

    def test_slo_has_error_budget_recording(self):
        with open(os.path.join(ROOT, "observability", "slo-recording-rules.yaml")) as f:
            content = f.read()
        assert "error_budget" in content, "Error budget recording rule must be defined"

    def test_slo_has_burn_rate_alert(self):
        with open(os.path.join(ROOT, "observability", "slo-recording-rules.yaml")) as f:
            content = f.read()
        assert "burn_rate" in content.lower() or "BurnRate" in content, "Error budget burn rate alert must be configured"

    def test_slo_has_mttr_tracking(self):
        with open(os.path.join(ROOT, "observability", "slo-recording-rules.yaml")) as f:
            content = f.read()
        assert "mttr" in content.lower() or "MTTR" in content, "MTTR tracking must be defined"

    def test_slo_covers_production_namespace(self):
        with open(os.path.join(ROOT, "observability", "slo-recording-rules.yaml")) as f:
            content = f.read()
        assert "production" in content, "SLO rules must target the production namespace"

    def test_slo_has_pod_availability_alert(self):
        with open(os.path.join(ROOT, "observability", "slo-recording-rules.yaml")) as f:
            content = f.read()
        assert "PodAvailability" in content or "pod_availability" in content


# ─── Module 5: Integration ────────────────────────────────────────────────────

class TestIntegration:
    """Cross-module coherence checks."""

    def test_argocd_targets_correct_repo(self):
        with open(os.path.join(ROOT, "argocd", "app-of-apps.yaml")) as f:
            content = f.read()
        assert "ramagopalb/yld-azure-aks-gitops-poc" in content, "ArgoCD must point to the correct GitHub repo"

    def test_terraform_outputs_support_argocd(self):
        with open(os.path.join(ROOT, "terraform", "outputs.tf")) as f:
            outputs = f.read()
        with open(os.path.join(ROOT, "argocd", "app-of-apps.yaml")) as f:
            argocd = f.read()
        # Both should reference the cluster
        assert "cluster" in outputs.lower()
        assert "kubernetes.default.svc" in argocd

    def test_statefulset_storage_class_matches_azure(self):
        with open(os.path.join(ROOT, "kubernetes", "stateful", "postgres-statefulset.yaml")) as f:
            content = f.read()
        assert "managed-premium" in content or "managed" in content, \
            "StatefulSet must use Azure-native StorageClass"

    def test_slo_alerts_reference_production_namespace(self):
        with open(os.path.join(ROOT, "observability", "slo-recording-rules.yaml")) as f:
            content = f.read()
        assert 'namespace="production"' in content or "production|staging" in content

    def test_rollout_analysis_uses_prometheus(self):
        with open(os.path.join(ROOT, "argocd", "rollout-bluegreen.yaml")) as f:
            content = f.read()
        assert "prometheus" in content.lower(), "Rollout AnalysisTemplate must use Prometheus metrics"

    def test_all_required_files_exist(self):
        """Smoke test — verify all key files are present."""
        required = [
            "terraform/main.tf",
            "terraform/variables.tf",
            "terraform/outputs.tf",
            "argocd/app-of-apps.yaml",
            "argocd/applicationset.yaml",
            "argocd/rollout-bluegreen.yaml",
            "kubernetes/stateful/postgres-statefulset.yaml",
            "kubernetes/stateful/backup-cronjob.yaml",
            "observability/slo-recording-rules.yaml",
            "README.md",
            ".gitignore",
        ]
        missing = [f for f in required if not os.path.exists(os.path.join(ROOT, f))]
        assert not missing, f"Missing required files: {missing}"
