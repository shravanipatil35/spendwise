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
    }
}