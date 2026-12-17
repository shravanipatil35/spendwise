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
    }
}