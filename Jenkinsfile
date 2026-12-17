pipeline {
    agent any

    options {
        timestamps()
        disableConcurrentBuilds()
    }

    environment {
        IMAGE_NAME = "django-task-api:${BUILD_NUMBER}"
    }

    stages {
        stage('Test') {
            steps {
                sh '''
                    python3 -m venv .venv-ci
                    . .venv-ci/bin/activate
                    python -m pip install --upgrade pip
                    pip install -r requirements.txt
                    python manage.py check
                    python manage.py test process_api -v 2
                '''
            }
        }

        stage('Build image') {
            steps {
                sh 'docker build --tag "$IMAGE_NAME" .'
            }
        }

        stage('Deployment approval') {
            when { branch 'main' }
            steps {
                timeout(time: 30, unit: 'MINUTES') {
                    input message: "Approve deployment of ${IMAGE_NAME}?", ok: 'Approve deployment'
                }
            }
        }

        stage('Deployment handoff') {
            when { branch 'main' }
            steps {
                echo 'Approval granted. Connect the deployment command for your ECS service here.'
            }
        }
    }
}
