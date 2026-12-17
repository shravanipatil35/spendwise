pipeline {
    agent any

    stages {
        stage('Checkout') {
            steps {
                git branch: 'main',
                    url: 'https://github.com/shravanipatil35/spendwise.git'
            }
        }

        stage('Verify Repository') {
            steps {
                sh '''
                    echo "Repository cloned successfully"
                    ls -la
                '''
            }
        }
    }
}