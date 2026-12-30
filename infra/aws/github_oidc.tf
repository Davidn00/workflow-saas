# Permite que GitHub Actions despliegue sin claves de AWS permanentes.

variable "github_owner_id" {
  description = "ID numérico del propietario en GitHub."
  type        = string
}

variable "github_repo_id" {
  description = "ID numérico del repositorio en GitHub."
  type        = string
}

variable "create_github_oidc_provider" {
  description = "Poner en false si la cuenta AWS ya tiene el proveedor de GitHub."
  type        = bool
  default     = true
}

resource "aws_iam_openid_connect_provider" "github" {
  count          = var.create_github_oidc_provider ? 1 : 0
  url            = "https://token.actions.githubusercontent.com"
  client_id_list = ["sts.amazonaws.com"]
}

data "aws_iam_openid_connect_provider" "github" {
  count = var.create_github_oidc_provider ? 0 : 1
  url   = "https://token.actions.githubusercontent.com"
}

resource "aws_iam_role" "github_deploy" {
  name = "${var.project_name}-github-deploy"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Principal = {
        Federated = var.create_github_oidc_provider ? aws_iam_openid_connect_provider.github[0].arn : data.aws_iam_openid_connect_provider.github[0].arn
      }
      Action = "sts:AssumeRoleWithWebIdentity"
      Condition = {
        StringEquals = {
          "token.actions.githubusercontent.com:aud" = "sts.amazonaws.com"
          # Solo este repositorio y su entorno "production".
          # Primer formato: repositorios nuevos (con IDs). Segundo: formato clásico.
          "token.actions.githubusercontent.com:sub" = [
            "repo:Davidn00@${var.github_owner_id}/workflow-saas@${var.github_repo_id}:environment:production",
            "repo:Davidn00/workflow-saas:environment:production",
          ]
        }
      }
    }]
  })
}

# Mínimo privilegio: ejecutar scripts solo en esta instancia.
resource "aws_iam_role_policy" "github_deploy" {
  name = "deploy-through-ssm"
  role = aws_iam_role.github_deploy.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = "ssm:SendCommand"
        Resource = [
          aws_instance.application.arn,
          "arn:aws:ssm:*::document/AWS-RunShellScript",
        ]
      },
      {
        Effect   = "Allow"
        Action   = "ssm:GetCommandInvocation"
        Resource = "*"
      },
    ]
  })
}

output "github_deploy_role_arn" {
  value = aws_iam_role.github_deploy.arn
}