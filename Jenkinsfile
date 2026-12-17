pipeline {
    agent any

    stages {
        stage('Build Backend Image') {
            steps {
                sh '''
                    docker build -t spendwise-backend:test \
                    -f backend/Dockerfile backend
                '''
            }
        }

        stage('Build Frontend Image') {
            steps {
                sh '''
                    docker build -t spendwise-frontend:test \
                    -f nginx/Dockerfile .
                '''
            }
        }

        stage('Verify Images') {
            steps {
                sh 'docker images | grep spendwise'
            }
        }

        stage('Login to ECR') {
            steps {
                withCredentials([usernamePassword(
                    credentialsId: 'aws-credentials',
                    usernameVariable: 'AWS_ACCESS_KEY_ID',
                    passwordVariable: 'AWS_SECRET_ACCESS_KEY'
                )]) {
                    sh '''
                        export AWS_DEFAULT_REGION=ap-south-1

                        aws ecr get-login-password --region ap-south-1 |
                        docker login \
                            --username AWS \
                            --password-stdin \
                            528314240329.dkr.ecr.ap-south-1.amazonaws.com
                    '''
                }
            }
        }

        stage('Push Images to ECR') {
            steps {
                sh '''
                    ECR=528314240329.dkr.ecr.ap-south-1.amazonaws.com

                    docker tag spendwise-backend:test $ECR/spendwise-dev-backend:v1
                    docker tag spendwise-frontend:test $ECR/spendwise-dev-frontend:v1

                    docker push $ECR/spendwise-dev-backend:v1
                    docker push $ECR/spendwise-dev-frontend:v1
                '''
            }
        }

        stage('Configure Kubernetes') {
            steps {
                withCredentials([usernamePassword(
                    credentialsId: 'aws-credentials',
                    usernameVariable: 'AWS_ACCESS_KEY_ID',
                    passwordVariable: 'AWS_SECRET_ACCESS_KEY'
                )]) {
                    sh '''
                        set +x
                        export AWS_DEFAULT_REGION=ap-south-1

                        aws eks update-kubeconfig \
                            --region ap-south-1 \
                            --name spendwise-dev-eks

                        kubectl apply -f k8s/namespace.yaml
                        kubectl apply -f k8s/configmap.yaml

                        SECRET_JSON=$(aws secretsmanager get-secret-value \
                            --secret-id 'arn:aws:secretsmanager:ap-south-1:528314240329:secret:rds!db-48158d79-9cc3-4034-8df1-f946da2bbe1c-uqfjcM' \
                            --query SecretString --output text)

                        DB_USER=$(printf '%s' "$SECRET_JSON" | python3 -c 'import json,sys; print(json.load(sys.stdin)["username"])')

                        DB_PASSWORD=$(printf '%s' "$SECRET_JSON" | python3 -c 'import json,sys; print(json.load(sys.stdin)["password"])')

                        SECRET_FILE=$(mktemp)
                        trap 'rm -f "$SECRET_FILE"' EXIT

                        kubectl create secret generic spendwise-db-secret \
                            --namespace spendwise \
                            --from-literal=DB_USER="$DB_USER" \
                            --from-literal=DB_PASSWORD="$DB_PASSWORD" \
                            --dry-run=client -o yaml > "$SECRET_FILE"

                        kubectl apply -f "$SECRET_FILE"

                        unset SECRET_JSON DB_USER DB_PASSWORD
                    '''
                }
            }
        }

        stage('Deploy to EKS') {
            steps {
                withCredentials([usernamePassword(
                    credentialsId: 'aws-credentials',
                    usernameVariable: 'AWS_ACCESS_KEY_ID',
                    passwordVariable: 'AWS_SECRET_ACCESS_KEY'
                )]) {
                    sh '''
                        export AWS_DEFAULT_REGION=ap-south-1

                        kubectl apply -f k8s/backend-service.yaml
                        kubectl apply -f k8s/backend-deployment.yaml

                        kubectl apply -f k8s/frontend-service.yaml
                        kubectl apply -f k8s/frontend-deployment.yaml

                        kubectl rollout status deployment/backend -n spendwise --timeout=180s
                        kubectl rollout status deployment/frontend -n spendwise --timeout=180s
                    '''
                }
            }
        }
    }
}