variable "cluster_name" {
  description = "AKS cluster name (also used as prefix for all resources)"
  type        = string
  default     = "yld-poc"
}

variable "location" {
  description = "Azure region for all resources"
  type        = string
  default     = "uksouth"
}

variable "environment" {
  description = "Environment tag"
  type        = string
  default     = "poc"
}

variable "kubernetes_version" {
  description = "Kubernetes version for AKS"
  type        = string
  default     = "1.29"
}

variable "vnet_cidr" {
  description = "VNet address space"
  type        = string
  default     = "10.1.0.0/16"
}

variable "aks_subnet_cidr" {
  description = "Subnet CIDR for AKS nodes"
  type        = string
  default     = "10.1.1.0/24"
}

variable "system_node_count" {
  description = "Initial node count for the system pool"
  type        = number
  default     = 2
}

variable "system_node_vm_size" {
  description = "VM size for system node pool"
  type        = string
  default     = "Standard_D2s_v3"
}

variable "user_node_vm_size" {
  description = "VM size for user (workload) node pool"
  type        = string
  default     = "Standard_D4s_v3"
}

variable "user_node_min_count" {
  description = "Minimum nodes in user pool"
  type        = number
  default     = 1
}

variable "user_node_max_count" {
  description = "Maximum nodes in user pool (for burst capacity)"
  type        = number
  default     = 5
}
