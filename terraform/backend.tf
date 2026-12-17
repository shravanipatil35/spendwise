terraform {
  backend "s3" {
    bucket       = "spendwise-terraform-state"
    key          = "spendwise/terraform.tfstate"
    region       = "ap-south-1"
    encrypt      = true
    use_lockfile = true
  }
}