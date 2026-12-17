pipeline {
    agent any

    stages {
        stage('Build Backend Image') {
            steps {
                sh '''
                    docker build \
                      -t spendwise-backend:test \
                      -f backend/Dockerfile \
                      backend
                '''
            }
        }

        stage('Verify Image') {
            steps {
                sh 'docker images spendwise-backend'
            }
        }
    }
}