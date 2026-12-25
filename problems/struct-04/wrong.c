#include <stdio.h>

struct Runner {
    char name[21];
    int total;
};

int main(void) {
    int n;
    struct Runner a[50];
    scanf("%d", &n);
    for (int i = 0; i < n; i++) {
        int m, s;
        scanf("%20s %d %d", a[i].name, &m, &s);
        a[i].total = m * 60 + s;
    }
    for (int i = 0; i < n - 1; i++) {
        for (int j = 0; j < n - 1 - i; j++) {
            if (a[j].total >= a[j + 1].total) {
                struct Runner t = a[j];
                a[j] = a[j + 1];
                a[j + 1] = t;
            }
        }
    }
    for (int i = 0; i < n; i++) {
        printf("%s\n", a[i].name);
    }
    return 0;
}
